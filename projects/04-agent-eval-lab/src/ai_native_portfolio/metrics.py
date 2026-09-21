from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from time import perf_counter
from typing import Callable, Iterable, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class Measurement:
    runs: int
    average_ms: float
    min_ms: float
    max_ms: float


def benchmark(fn: Callable[[], T], runs: int = 100) -> Measurement:
    values: list[float] = []
    for _ in range(runs):
        start = perf_counter()
        fn()
        values.append((perf_counter() - start) * 1000)
    return Measurement(runs, mean(values), min(values), max(values))


def rate(values: Iterable[bool]) -> float:
    items = list(values)
    if not items:
        return 0.0
    return sum(1 for item in items if item) / len(items)
