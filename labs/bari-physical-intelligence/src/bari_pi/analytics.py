"""Bounded, explainable analytics for persisted BARI PI observations.

This module intentionally uses transparent robust statistics only. It does not
make control decisions, issue commands, or certify asset condition.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from statistics import median
from typing import Iterable


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile requires at least one value")
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _as_utc(value: str | datetime) -> datetime:
    parsed = datetime.fromisoformat(value) if isinstance(value, str) else value
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("observation timestamps must include a timezone offset")
    return parsed.astimezone(timezone.utc)


def detect_observation_anomalies(
    observations: Iterable[object],
    *,
    now: datetime,
    window_hours: int = 24,
    baseline_hours: int = 168,
    min_samples: int = 5,
    threshold: float = 3.5,
    min_quality: float = 0.5,
    limit: int = 100,
    truncated: bool = False,
) -> dict:
    """Compare recent observations to a prior per-asset robust baseline.

    Series identity is domain + source + metric + unit. Baseline and evaluation
    windows do not overlap. Low-quality readings and future timestamps are
    excluded. A zero-dispersion baseline yields a review finding without
    inventing a normalized score.
    """
    now_utc = _as_utc(now)
    current_start = now_utc - timedelta(hours=window_hours)
    baseline_start = current_start - timedelta(hours=baseline_hours)

    series: dict[tuple[str, str, str, str], dict[str, list[tuple[datetime, object]]]] = {}
    samples_considered = 0
    baseline_samples_considered = 0

    for row in observations:
        try:
            observed_at = _as_utc(row.observed_at)
            quality = float(row.quality)
            value = float(row.value)
        except (AttributeError, TypeError, ValueError, OverflowError):
            continue
        if observed_at > now_utc or quality < min_quality:
            continue
        if not all(map(lambda x: isinstance(x, str) and x, (row.domain, row.source_id, row.metric, row.unit))):
            continue
        key = (row.domain, row.source_id, row.metric, row.unit)
        bucket = "baseline" if baseline_start <= observed_at < current_start else (
            "current" if current_start <= observed_at <= now_utc else None
        )
        if bucket is None:
            continue
        series.setdefault(key, {"baseline": [], "current": []})[bucket].append((observed_at, row))
        if bucket == "baseline":
            baseline_samples_considered += 1
        else:
            samples_considered += 1

    findings: list[dict] = []
    evaluated_series = 0
    skipped_series = 0

    for (domain, source_id, metric, unit), buckets in series.items():
        baseline_rows = buckets["baseline"]
        if len(baseline_rows) < min_samples:
            skipped_series += 1
            continue
        evaluated_series += 1
        baseline_values = [float(row.value) for _, row in baseline_rows]
        baseline_median = median(baseline_values)
        deviations = [abs(value - baseline_median) for value in baseline_values]
        mad = median(deviations)
        q1 = _percentile(baseline_values, 0.25)
        q3 = _percentile(baseline_values, 0.75)
        robust_scale = max(1.4826 * mad, (q3 - q1) / 1.349)
        epsilon = max(1e-12, abs(baseline_median) * 1e-9)

        for observed_at, row in buckets["current"]:
            value = float(row.value)
            delta = value - baseline_median
            if robust_scale <= epsilon:
                if abs(delta) <= epsilon:
                    continue
                score = None
                severity = "review"
                explanation = (
                    "The reading differs from a zero-dispersion historical baseline; "
                    "a normalized anomaly score is unavailable."
                )
            else:
                score = delta / robust_scale
                if abs(score) < threshold:
                    continue
                severity = "high" if abs(score) >= threshold * 2 else "medium"
                explanation = (
                    f"The reading is {abs(score):.2f} robust scale units "
                    f"{'above' if delta > 0 else 'below'} the historical median."
                )
            findings.append({
                "event_id": row.event_id,
                "domain": domain,
                "source_id": source_id,
                "metric": metric,
                "value": value,
                "unit": unit,
                "quality": float(row.quality),
                "observed_at": observed_at,
                "baseline_sample_count": len(baseline_values),
                "baseline_median": float(baseline_median),
                "baseline_mad": float(mad),
                "baseline_robust_scale": float(robust_scale),
                "deviation_from_median": float(delta),
                "robust_z_score": float(score) if score is not None else None,
                "direction": "above_baseline" if delta > 0 else "below_baseline",
                "severity": severity,
                "explanation": explanation,
                "action": "Review the source reading and operating context; no control action was taken.",
            })

    findings.sort(
        key=lambda item: (
            item["robust_z_score"] is None,
            abs(item["robust_z_score"] or 0.0),
            item["observed_at"],
        ),
        reverse=True,
    )
    return {
        "generated_at": now_utc,
        "baseline_start": baseline_start,
        "evaluation_start": current_start,
        "evaluation_end": now_utc,
        "baseline_hours": baseline_hours,
        "window_hours": window_hours,
        "minimum_baseline_samples": min_samples,
        "robust_score_threshold": threshold,
        "minimum_quality": min_quality,
        "observations_considered": samples_considered + baseline_samples_considered,
        "baseline_observations_considered": baseline_samples_considered,
        "evaluation_observations_considered": samples_considered,
        "series_evaluated": evaluated_series,
        "series_skipped_insufficient_baseline": skipped_series,
        "anomaly_count": len(findings),
        "truncated": bool(truncated or len(findings) > limit),
        "returned_count": min(len(findings), limit),
        "anomalies": findings[:limit],
        "interpretation": (
            "Statistical review signals only. Results depend on data quality and the selected "
            "baseline; they are not alarms, diagnoses, maintenance instructions or safety decisions."
        ),
    }
