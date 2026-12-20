from pathlib import Path
import json

import pytest

from bari_agentic_lab.durable import DurableAgentControlPlane


def test_checkpoint_survives_new_runtime_and_resumes_only_pending_write(tmp_path: Path):
    first = DurableAgentControlPlane(tmp_path)
    blocked = first.run("Prepare a governed change", "run-001")
    assert blocked.status == "blocked_pending_approval"
    checkpoint = tmp_path / "checkpoints" / "run-001.json"
    assert checkpoint.exists()

    second = DurableAgentControlPlane(tmp_path)
    resumed = second.resume("run-001", "APPROVAL-123")
    assert resumed.status == "staged"
    assert (tmp_path / "staged/run-001/agent-proposal.md").exists()
    assert len(resumed.observations) == 1
    assert len([e for e in resumed.events if e["type"] == "tool_executed"]) == 2


def test_completed_resume_is_noop_and_does_not_duplicate_events(tmp_path: Path):
    runtime = DurableAgentControlPlane(tmp_path)
    runtime.run("Prepare docs", "run-002")
    completed = runtime.resume("run-002", "APPROVAL-456")
    event_count = len(completed.events)
    replay = DurableAgentControlPlane(tmp_path).resume("run-002", "APPROVAL-789")
    assert replay.status == "staged"
    assert len(replay.events) == event_count


def test_run_id_traversal_and_short_approval_are_rejected(tmp_path: Path):
    runtime = DurableAgentControlPlane(tmp_path)
    with pytest.raises(ValueError):
        runtime.run("objective", "../escape")
    runtime.run("objective", "run-003")
    with pytest.raises(ValueError):
        runtime.resume("run-003", "short")


def test_duplicate_run_requires_resume(tmp_path: Path):
    runtime = DurableAgentControlPlane(tmp_path)
    runtime.run("objective", "run-004")
    with pytest.raises(FileExistsError):
        runtime.run("objective again", "run-004")


def test_checkpoint_tampering_is_rejected(tmp_path: Path):
    runtime = DurableAgentControlPlane(tmp_path)
    runtime.run("objective", "run-005")
    path = tmp_path / "checkpoints/run-005.json"
    data = json.loads(path.read_text())
    data["run_id"] = "../escape"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        runtime.resume("run-005", "APPROVAL-123")


def test_idempotency_key_is_stable(tmp_path: Path):
    runtime = DurableAgentControlPlane(tmp_path)
    state = runtime.run("objective", "run-006")
    assert runtime.idempotency_key(state) == DurableAgentControlPlane(tmp_path).idempotency_key(state)
