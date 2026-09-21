from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class WorkerProfile:
    worker_id: str
    worker_type: str
    skills: set[str]
    countries: set[str]
    allowed_side_effects: set[str]
    capacity: int = 1
    assigned: int = 0


@dataclass(slots=True)
class WorkUnit:
    work_id: str
    required_skill: str
    country: str
    side_effect: str


@dataclass(slots=True)
class Assignment:
    work_id: str
    worker_id: str | None
    status: str
    reason: str


class WorkforceControlTower:
    def __init__(self) -> None:
        self.workers: dict[str, WorkerProfile] = {}
        self.assignments: list[Assignment] = []

    def register(self, worker: WorkerProfile) -> None:
        if worker.capacity < 1:
            raise ValueError("capacity must be at least one")
        if worker.worker_type not in {"human", "agent"}:
            raise ValueError("worker_type must be human or agent")
        self.workers[worker.worker_id] = worker

    def assign(self, work: WorkUnit) -> Assignment:
        eligible = [
            w for w in self.workers.values()
            if work.required_skill in w.skills
            and (not w.countries or work.country in w.countries)
            and work.side_effect in w.allowed_side_effects
            and w.assigned < w.capacity
        ]
        if not eligible:
            result = Assignment(work.work_id, None, "unassigned", "no_authorized_capacity")
            self.assignments.append(result)
            return result
        worker = min(eligible, key=lambda w: (w.assigned / w.capacity, w.worker_type == "agent", w.worker_id))
        worker.assigned += 1
        result = Assignment(work.work_id, worker.worker_id, "assigned", "authorized_capacity")
        self.assignments.append(result)
        return result

    def release(self, worker_id: str) -> None:
        worker = self.workers[worker_id]
        worker.assigned = max(0, worker.assigned - 1)

    def utilization(self) -> dict[str, float]:
        return {w.worker_id: w.assigned / w.capacity for w in self.workers.values()}
