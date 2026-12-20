from pathlib import Path

import pytest

from bari_agentic_lab.runtime import (
    AgentControlPlane,
    Decision,
    PolicyEngine,
    Risk,
    ToolRegistry,
    ToolRequest,
)


def test_no_approval_blocks_write_and_leaves_workspace_empty(tmp_path: Path):
    state = AgentControlPlane(tmp_path).run("Improve the project README")
    assert state.status == "blocked_pending_approval"
    assert state.result["decision"] == "BLOCK"
    assert not (tmp_path / "staged" / "agent-proposal.md").exists()


def test_approval_allows_staging_and_records_digest(tmp_path: Path):
    state = AgentControlPlane(tmp_path, lambda _proposal: "APPROVAL-123").run("Improve docs")
    staged = tmp_path / "staged" / "agent-proposal.md"
    assert state.status == "staged"
    assert staged.exists()
    assert state.result["decision"] == "ALLOW"
    assert len(state.result["sha256"]) == 64
    assert any(event["type"] == "approval_recorded" for event in state.events)


def test_policy_denies_unknown_tool():
    decision = PolicyEngine().evaluate(ToolRequest("shell.exec", {}, Risk.HIGH))
    assert decision.decision is Decision.DENY


def test_policy_requires_approval_for_write():
    policy = PolicyEngine()
    request = ToolRequest("workspace.stage", {}, Risk.WRITE)
    assert policy.evaluate(request).decision is Decision.REQUIRE_APPROVAL
    assert policy.evaluate(request, "APPROVAL-123").decision is Decision.ALLOW


def test_registry_rejects_risk_escalation():
    registry = ToolRegistry()
    registry.register("safe.read", Risk.READ, lambda _args: {"ok": True})
    with pytest.raises(PermissionError):
        registry.execute(ToolRequest("safe.read", {}, Risk.HIGH), PolicyEngine({"safe.read"}))


def test_workspace_path_traversal_is_rejected(tmp_path: Path):
    runtime = AgentControlPlane(tmp_path, lambda _proposal: "APPROVAL-123")
    with pytest.raises(ValueError):
        runtime._stage_change({"path": "../escape.txt", "content": "no"})


def test_empty_objective_is_rejected(tmp_path: Path):
    with pytest.raises(ValueError):
        AgentControlPlane(tmp_path).run("   ")


def test_event_log_has_lifecycle_boundaries(tmp_path: Path):
    state = AgentControlPlane(tmp_path).run("Review controls")
    kinds = [event["type"] for event in state.events]
    assert kinds[0] == "run_started"
    assert "tool_executed" in kinds
    assert kinds[-1] == "run_finished"


def test_staging_is_idempotent_for_same_content_and_rejects_conflicts(tmp_path: Path):
    runtime = AgentControlPlane(tmp_path, lambda _proposal: "APPROVAL-123")
    first = runtime._stage_change({"path": "staged/retry.txt", "content": "same"})
    replay = runtime._stage_change({"path": "staged/retry.txt", "content": "same"})
    assert first["sha256"] == replay["sha256"]
    assert replay["idempotent_replay"] is True
    with pytest.raises(FileExistsError):
        runtime._stage_change({"path": "staged/retry.txt", "content": "different"})


def test_explicit_empty_allowlist_denies_every_tool():
    policy = PolicyEngine(allowed_tools=set())
    decision = policy.evaluate(ToolRequest("portfolio.read", {}, Risk.READ))
    assert decision.decision is Decision.DENY
