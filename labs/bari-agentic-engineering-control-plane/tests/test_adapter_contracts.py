from pathlib import Path

import pytest

from bari_agentic_lab.adapters.contracts import (
    AgentResult,
    AgentTask,
    TaskStatus,
    validate_result,
    validate_task,
)


def test_validate_task_and_hash_changed_workspace_file(tmp_path: Path):
    task = AgentTask("task-01", "Improve the local README")
    validate_task(task)
    artifact = tmp_path / "README.md"
    artifact.write_text("reviewed proposal", encoding="utf-8")
    result = AgentResult("task-01", TaskStatus.COMPLETED, "Prepared one proposal", ("README.md",))
    evidence = validate_result(task, result, tmp_path)
    assert evidence[0].relative_path == "README.md"
    assert evidence[0].size_bytes == len(b"reviewed proposal")
    assert len(evidence[0].sha256) == 64


def test_reject_task_id_mismatch_and_path_traversal(tmp_path: Path):
    task = AgentTask("task-02", "Inspect docs")
    with pytest.raises(ValueError):
        validate_result(task, AgentResult("other", TaskStatus.COMPLETED, "Done"), tmp_path)
    with pytest.raises(ValueError):
        validate_result(task, AgentResult("task-02", TaskStatus.COMPLETED, "Done", ("../escape",)), tmp_path)


def test_reject_symlink_evidence(tmp_path: Path):
    outside = tmp_path.parent / "outside-agent-file.txt"
    outside.write_text("not workspace evidence", encoding="utf-8")
    (tmp_path / "linked.txt").symlink_to(outside)
    task = AgentTask("task-03", "Check file")
    result = AgentResult("task-03", TaskStatus.COMPLETED, "Reported symlink", ("linked.txt",))
    with pytest.raises(ValueError, match="symlink"):
        validate_result(task, result, tmp_path)


def test_reject_oversized_and_excessive_changes(tmp_path: Path):
    task = AgentTask("task-04", "Review changes", max_changed_files=1, max_file_bytes=4)
    (tmp_path / "large.txt").write_text("12345", encoding="utf-8")
    result = AgentResult("task-04", TaskStatus.COMPLETED, "One file", ("large.txt",))
    with pytest.raises(ValueError, match="size limit"):
        validate_result(task, result, tmp_path)
    too_many = AgentResult("task-04", TaskStatus.COMPLETED, "Two files", ("large.txt", "other.txt"))
    with pytest.raises(ValueError, match="more changed files"):
        validate_result(task, too_many, tmp_path)


def test_reject_unsupported_capabilities():
    task = AgentTask("task-05", "Run untrusted command", allowed_capabilities=("shell",))
    with pytest.raises(ValueError):
        validate_task(task)


def test_malformed_task_and_result_types_are_rejected(tmp_path: Path):
    with pytest.raises(ValueError):
        validate_task(AgentTask("task-06", 42))  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        validate_task(AgentTask(123, "objective"))  # type: ignore[arg-type]
    task = AgentTask("task-07", "Review files")
    with pytest.raises(ValueError):
        validate_result(task, AgentResult("task-07", TaskStatus.COMPLETED, 42), tmp_path)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        validate_result(task, AgentResult("task-07", TaskStatus.COMPLETED, "Done", (42,)), tmp_path)  # type: ignore[arg-type]
