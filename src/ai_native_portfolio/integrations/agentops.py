from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, asdict
from time import monotonic
from typing import Any, Iterator

from .telemetry import NoopTracer


@dataclass
class AgentStepEvidence:
    mission_id: str
    agent_id: str
    step: str
    tool: str | None
    status: str = "running"
    duration_ms: float = 0.0
    error_type: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class AgentOpsRecorder:
    """Small AgentOps layer that maps agent steps to OpenTelemetry-style spans."""

    def __init__(self, tracer: Any | None = None) -> None:
        self.tracer = tracer or NoopTracer()
        self.evidence: list[AgentStepEvidence] = []

    @contextmanager
    def step(self, *, mission_id: str, agent_id: str, step: str, tool: str | None = None) -> Iterator[AgentStepEvidence]:
        item = AgentStepEvidence(mission_id, agent_id, step, tool)
        started = monotonic()
        with self.tracer.start_as_current_span(f"agent.{step}") as span:
            span.set_attribute("agent.mission_id", mission_id)
            span.set_attribute("agent.id", agent_id)
            span.set_attribute("agent.step", step)
            if tool:
                span.set_attribute("agent.tool", tool)
            try:
                yield item
                if item.status == "running":
                    item.status = "ok"
            except Exception as exc:
                item.status = "error"
                item.error_type = type(exc).__name__
                span.record_exception(exc)
                raise
            finally:
                item.duration_ms = round((monotonic() - started) * 1000, 3)
                span.set_attribute("agent.status", item.status)
                span.set_attribute("agent.duration_ms", item.duration_ms)
                self.evidence.append(item)

    def summary(self) -> dict:
        total = len(self.evidence)
        errors = sum(x.status == "error" for x in self.evidence)
        return {
            "steps": total,
            "errors": errors,
            "error_rate": round(errors / total, 4) if total else 0.0,
            "evidence": [x.to_dict() for x in self.evidence],
        }
