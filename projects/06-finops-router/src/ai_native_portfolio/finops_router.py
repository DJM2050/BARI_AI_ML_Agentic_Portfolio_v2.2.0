from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModelProfile:
    name: str
    quality: float
    latency_ms: int
    cost_per_1k_tokens: float


@dataclass(slots=True)
class RouteRequest:
    min_quality: float
    max_latency_ms: int
    estimated_tokens: int
    budget_usd: float


def estimated_cost(model: ModelProfile, tokens: int) -> float:
    return model.cost_per_1k_tokens * tokens / 1000


def route(models: list[ModelProfile], request: RouteRequest) -> ModelProfile:
    eligible = [
        m for m in models
        if m.quality >= request.min_quality
        and m.latency_ms <= request.max_latency_ms
        and estimated_cost(m, request.estimated_tokens) <= request.budget_usd
    ]
    if not eligible:
        raise ValueError("No model satisfies quality, latency, and budget constraints")
    return min(eligible, key=lambda m: (estimated_cost(m, request.estimated_tokens), -m.quality, m.latency_ms))
