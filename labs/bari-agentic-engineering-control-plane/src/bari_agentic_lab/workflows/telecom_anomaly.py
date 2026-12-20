"""WF-04: read-only telecom KPI anomaly triage reference workflow."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class TelecomKPI:
    site_id: str
    accessibility_pct: float
    drop_rate_pct: float
    throughput_mbps: float
    energy_kwh: float


@dataclass(frozen=True)
class TelecomAnomaly:
    site_id: str
    signals: tuple[str, ...]
    severity: str
    status: str
    action_boundary: str


def investigate_kpi(record: TelecomKPI) -> TelecomAnomaly:
    if not isinstance(record.site_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", record.site_id):
        raise ValueError("site_id is invalid")
    values = {
        "accessibility_pct": record.accessibility_pct,
        "drop_rate_pct": record.drop_rate_pct,
        "throughput_mbps": record.throughput_mbps,
        "energy_kwh": record.energy_kwh,
    }
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in values.values()):
        raise ValueError("KPI values must be finite non-negative numbers")
    if record.accessibility_pct > 100 or record.drop_rate_pct > 100:
        raise ValueError("percentage KPIs must not exceed 100")
    signals: list[str] = []
    if record.accessibility_pct < 97.0:
        signals.append("accessibility_below_reference")
    if record.drop_rate_pct > 2.0:
        signals.append("drop_rate_above_reference")
    if record.throughput_mbps < 10.0:
        signals.append("throughput_below_reference")
    if record.energy_kwh > 500.0:
        signals.append("energy_consumption_above_reference")
    critical = (
        record.accessibility_pct < 90.0
        or record.drop_rate_pct > 5.0
        or len(signals) >= 3
    )
    severity = "critical" if critical else ("warning" if signals else "normal")
    return TelecomAnomaly(
        site_id=record.site_id,
        signals=tuple(signals),
        severity=severity,
        status="requires_noc_investigation" if signals else "no_anomaly_detected",
        action_boundary="read_only_analysis_only; no network configuration or remediation was executed",
    )
