"""Framework-neutral contract for isolated external agent runtimes.

This contract validates task metadata and returned workspace evidence. It does
not launch OpenHands or create an OS/container sandbox.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
from pathlib import Path
import re
from typing import Protocol


class TaskStatus(str, Enum):
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_APPROVAL = "needs_approval"


@dataclass(frozen=True)
class AgentTask:
    task_id: str
    objective: str
    constraints: tuple[str, ...] = ()
    allowed_capabilities: tuple[str, ...] = ("read_workspace", "propose_changes")
    max_changed_files: int = 20
    max_file_bytes: int = 65_536


@dataclass(frozen=True)
class AgentResult:
    task_id: str
    status: TaskStatus
    summary: str
    changed_files: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class FileEvidence:
    relative_path: str
    size_bytes: int
    sha256: str


class AgentRuntimeAdapter(Protocol):
    """Adapter contract; implementation must use an externally managed sandbox."""

    name: str

    def execute(self, task: AgentTask, isolated_workspace: Path) -> AgentResult:
        """Run task in a disposable, policy-constrained workspace."""
        ...


_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def validate_task(task: AgentTask) -> None:
    if not isinstance(task.task_id, str) or not _TASK_ID.fullmatch(task.task_id):
        raise ValueError("task_id must be 1-64 safe letters, digits, underscores or hyphens")
    if not isinstance(task.objective, str) or not task.objective.strip() or len(task.objective) > 4_000:
        raise ValueError("objective must contain 1-4000 characters")
    if not isinstance(task.constraints, tuple) or len(task.constraints) > 40 or any(not isinstance(item, str) or not item.strip() or len(item) > 1_000 for item in task.constraints):
        raise ValueError("constraints must be non-empty strings of at most 1000 characters")
    if not isinstance(task.allowed_capabilities, tuple) or not task.allowed_capabilities or not all(isinstance(item, str) for item in task.allowed_capabilities) or not set(task.allowed_capabilities) <= {
        "read_workspace", "propose_changes", "run_tests"
    }:
        raise ValueError("requested capabilities exceed the adapter contract")
    if not 1 <= task.max_changed_files <= 100:
        raise ValueError("max_changed_files must be between 1 and 100")
    if not 1 <= task.max_file_bytes <= 1_048_576:
        raise ValueError("max_file_bytes must be between 1 byte and 1 MiB")


def validate_result(task: AgentTask, result: AgentResult, workspace: Path) -> tuple[FileEvidence, ...]:
    """Validate adapter output against the declared task and workspace boundary."""
    validate_task(task)
    if result.task_id != task.task_id:
        raise ValueError("adapter result task_id does not match submitted task")
    if not isinstance(result.status, TaskStatus):
        raise ValueError("adapter result status is invalid")
    if not isinstance(result.summary, str) or not result.summary.strip() or len(result.summary) > 4_000:
        raise ValueError("adapter result summary must contain 1-4000 characters")
    if len(result.changed_files) > task.max_changed_files:
        raise ValueError("adapter reported more changed files than permitted")
    root = workspace.resolve(strict=True)
    evidence: list[FileEvidence] = []
    seen: set[str] = set()
    for raw in result.changed_files:
        if not isinstance(raw, str) or not raw:
            raise ValueError("changed file paths must be non-empty strings")
        relative = Path(raw)
        if relative.is_absolute() or not relative.parts or ".." in relative.parts:
            raise ValueError("changed file must be a safe workspace-relative path")
        normalized = relative.as_posix()
        if normalized in seen:
            raise ValueError("duplicate changed-file entry")
        seen.add(normalized)
        candidate = root / relative
        # Reject symlinks in every component, including links resolving inside root.
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("symlink paths are not accepted as change evidence")
        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise ValueError("changed file is missing, not a regular file, or escapes workspace")
        payload = resolved.read_bytes()
        if len(payload) > task.max_file_bytes:
            raise ValueError("changed file exceeds the task's per-file size limit")
        evidence.append(FileEvidence(normalized, len(payload), hashlib.sha256(payload).hexdigest()))
    return tuple(evidence)
