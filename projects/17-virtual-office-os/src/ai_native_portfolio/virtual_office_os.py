from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class OfficeWorker:
    worker_id: str
    worker_type: str
    skills: set[str]
    max_risk: int


@dataclass(slots=True)
class OfficeTask:
    task_id: str
    objective: str
    required_skill: str
    risk: int
    context: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Handoff:
    task_id: str
    from_worker: str
    to_worker: str
    objective: str
    context: list[str]
    acceptance_criteria: list[str]


class VirtualOfficeOS:
    """Human + agent work routing with explicit context and handoff evidence."""

    def __init__(self) -> None:
        self.workers: dict[str, OfficeWorker] = {}

    def register(self, worker: OfficeWorker) -> None:
        if worker.worker_type not in {"human", "agent"}:
            raise ValueError("worker_type must be human or agent")
        self.workers[worker.worker_id] = worker

    def route(self, task: OfficeTask) -> str | None:
        eligible = [w for w in self.workers.values() if task.required_skill in w.skills and task.risk <= w.max_risk]
        if not eligible:
            return None
        # Prefer an agent for low-risk work; prefer a human at higher risk.
        eligible.sort(key=lambda w: ((task.risk >= 3 and w.worker_type != "human"), (task.risk < 3 and w.worker_type != "agent"), w.worker_id))
        return eligible[0].worker_id

    def handoff(self, task: OfficeTask, from_worker: str, to_worker: str, acceptance_criteria: list[str]) -> Handoff:
        if from_worker not in self.workers or to_worker not in self.workers:
            raise ValueError("unknown_worker")
        return Handoff(
            task_id=task.task_id,
            from_worker=from_worker,
            to_worker=to_worker,
            objective=task.objective,
            context=list(task.context),
            acceptance_criteria=list(acceptance_criteria),
        )
