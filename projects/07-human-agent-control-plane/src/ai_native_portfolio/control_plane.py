from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .models import TraceEvent


@dataclass(slots=True)
class Mission:
    objective: str
    artifact: str = ""
    traces: list[TraceEvent] = field(default_factory=list)


class ControlPlane:
    def __init__(self, coder: Callable[[str], str], tester: Callable[[str], bool], critic: Callable[[str], bool], verifier: Callable[[str], bool]):
        self.coder = coder
        self.tester = tester
        self.critic = critic
        self.verifier = verifier

    def run(self, mission: Mission) -> Mission:
        mission.traces.append(TraceEvent("planner", "ok", f"Scoped objective: {mission.objective}"))
        artifact = self.coder(mission.objective)
        mission.traces.append(TraceEvent("coder", "ok", "Candidate artifact produced"))
        if not self.tester(artifact):
            mission.traces.append(TraceEvent("tester", "failed", "Automated test rejected candidate"))
            return mission
        mission.traces.append(TraceEvent("tester", "ok", "Automated tests passed"))
        if not self.critic(artifact):
            mission.traces.append(TraceEvent("critic", "failed", "Maintainability/risk review rejected candidate"))
            return mission
        mission.traces.append(TraceEvent("critic", "ok", "Critic accepted candidate"))
        if not self.verifier(artifact):
            mission.traces.append(TraceEvent("verifier", "failed", "Independent verification failed"))
            return mission
        mission.traces.append(TraceEvent("verifier", "ok", "Independent verification passed"))
        mission.artifact = artifact
        return mission
