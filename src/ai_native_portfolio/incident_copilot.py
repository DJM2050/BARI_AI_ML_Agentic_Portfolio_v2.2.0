from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Evidence:
    source: str
    key: str
    value: str


@dataclass(slots=True)
class Hypothesis:
    cause: str
    confidence: float
    evidence: list[str]


def investigate(evidence: list[Evidence]) -> list[Hypothesis]:
    keys = {(e.key, e.value) for e in evidence}
    hypotheses: list[Hypothesis] = []
    if ("deploy", "recent") in keys and ("errors", "spike") in keys:
        hypotheses.append(Hypothesis("recent deployment regression", 0.9, ["recent deploy", "error spike"]))
    if ("db_latency", "high") in keys and ("api_latency", "high") in keys:
        hypotheses.append(Hypothesis("database latency is propagating to API", 0.85, ["db latency", "api latency"]))
    if ("cpu", "high") in keys and ("traffic", "normal") in keys:
        hypotheses.append(Hypothesis("compute regression or runaway worker", 0.65, ["high CPU", "normal traffic"]))
    return sorted(hypotheses, key=lambda h: h.confidence, reverse=True)
