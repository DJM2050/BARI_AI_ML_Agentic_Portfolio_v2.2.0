from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable
import json
import time
import uuid


@dataclass(frozen=True)
class ProjectEvent:
    run_id: str
    project: str
    status: str
    duration_ms: float
    result: Any

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_with_evidence(project: str, fn: Callable[[], Any]) -> dict[str, Any]:
    """Execute a project demonstration and return auditable local evidence."""
    run_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        result = fn()
        status = "passed"
    except Exception as exc:
        duration = round((time.perf_counter() - started) * 1000, 3)
        return ProjectEvent(run_id, project, "failed", duration, {
            "error_type": type(exc).__name__, "message": str(exc)
        }).to_dict()
    duration = round((time.perf_counter() - started) * 1000, 3)
    return ProjectEvent(run_id, project, status, duration, result).to_dict()


def load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def append_audit(path: str | Path, event: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    if target.exists():
        rows = json.loads(target.read_text(encoding="utf-8"))
    rows.append(event)
    target.write_text(json.dumps(rows, indent=2, default=str), encoding="utf-8")
