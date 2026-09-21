from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from statistics import median


@dataclass(frozen=True, slots=True)
class EventRecord:
    case_id: str
    activity: str
    start_ts: datetime
    end_ts: datetime
    resource: str = ""
    automated: bool = False


@dataclass(slots=True)
class ProcessMetrics:
    cases: int
    variants: int
    median_cycle_hours: float
    p95_cycle_hours: float
    sla_breach_rate: float
    rework_events: int
    bottleneck_edge: str | None
    bottleneck_wait_hours: float


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * p)))
    return ordered[idx]


def analyze(events: list[EventRecord], sla_hours: float) -> ProcessMetrics:
    if sla_hours <= 0:
        raise ValueError("sla_hours must be positive")
    if not events:
        return ProcessMetrics(0, 0, 0.0, 0.0, 0.0, 0, None, 0.0)

    by_case: dict[str, list[EventRecord]] = {}
    for event in events:
        if event.end_ts < event.start_ts:
            raise ValueError("event end_ts cannot precede start_ts")
        by_case.setdefault(event.case_id, []).append(event)

    cycles: list[float] = []
    paths: set[tuple[str, ...]] = set()
    breaches = 0
    rework = 0
    edge_waits: dict[str, list[float]] = {}

    for case_events in by_case.values():
        ordered = sorted(case_events, key=lambda e: e.start_ts)
        path = tuple(e.activity for e in ordered)
        paths.add(path)
        rework += len(path) - len(set(path))
        cycle = (max(e.end_ts for e in ordered) - min(e.start_ts for e in ordered)).total_seconds() / 3600
        cycles.append(cycle)
        breaches += int(cycle > sla_hours)
        for left, right in zip(ordered, ordered[1:]):
            wait = max(0.0, (right.start_ts - left.end_ts).total_seconds() / 3600)
            edge_waits.setdefault(f"{left.activity} -> {right.activity}", []).append(wait)

    bottleneck_edge = None
    bottleneck_wait = 0.0
    if edge_waits:
        means = {edge: sum(vals) / len(vals) for edge, vals in edge_waits.items()}
        bottleneck_edge, bottleneck_wait = max(means.items(), key=lambda item: item[1])

    return ProcessMetrics(
        cases=len(by_case),
        variants=len(paths),
        median_cycle_hours=median(cycles),
        p95_cycle_hours=_percentile(cycles, 0.95),
        sla_breach_rate=breaches / len(by_case),
        rework_events=rework,
        bottleneck_edge=bottleneck_edge,
        bottleneck_wait_hours=bottleneck_wait,
    )
