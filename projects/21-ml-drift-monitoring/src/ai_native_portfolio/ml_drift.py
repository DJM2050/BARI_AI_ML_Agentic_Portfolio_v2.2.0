from __future__ import annotations

from dataclasses import dataclass, asdict
from math import log
from statistics import mean, pstdev


@dataclass(frozen=True)
class DriftReport:
    psi: float
    mean_shift_std: float
    drifted: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _hist(values: list[float], lo: float, hi: float, bins: int) -> list[float]:
    if bins <= 0:
        raise ValueError('bins must be positive')
    width = (hi - lo) / bins or 1.0
    counts = [0] * bins
    for v in values:
        idx = min(bins - 1, max(0, int((v - lo) / width)))
        counts[idx] += 1
    total = max(1, len(values))
    return [c / total for c in counts]


def population_stability_index(reference: list[float], current: list[float], bins: int = 10) -> float:
    if not reference or not current:
        raise ValueError('reference and current must be non-empty')
    lo, hi = min(reference + current), max(reference + current)
    a, b = _hist(reference, lo, hi, bins), _hist(current, lo, hi, bins)
    eps = 1e-6
    return round(sum((y-x) * log((y+eps)/(x+eps)) for x,y in zip(a,b)), 6)


def detect_numeric_drift(reference: list[float], current: list[float], *, psi_threshold: float = 0.2, mean_shift_threshold: float = 0.5) -> DriftReport:
    psi = population_stability_index(reference, current)
    sigma = pstdev(reference) or 1.0
    shift = abs(mean(current) - mean(reference)) / sigma
    return DriftReport(psi, round(shift,4), psi >= psi_threshold or shift >= mean_shift_threshold)


def training_serving_skew(training_features: dict[str,float], serving_features: dict[str,float], tolerance: float = 1e-9) -> list[str]:
    keys = set(training_features) | set(serving_features)
    return sorted(k for k in keys if k not in training_features or k not in serving_features or abs(training_features[k]-serving_features[k]) > tolerance)
