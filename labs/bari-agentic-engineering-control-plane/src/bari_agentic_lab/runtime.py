"""Deterministic agent runtime with explicit tool policy and human approval.

This module intentionally uses only the Python standard library. It does not call
an LLM, network service, shell, Git client, or production system.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Callable


class Risk(str, Enum):
    READ = "read"
    WRITE = "write"
    HIGH = "high"


class Decision(str, Enum):
    ALLOW = "allow"
    REQUIRE_APPROVAL = "require_approval"
    DENY = "deny"


@dataclass(frozen=True)
class ToolRequest:
    tool: str
    arguments: dict[str, Any]
    risk: Risk


@dataclass(frozen=True)
class PolicyDecision:
    decision: Decision
    reason: str


@dataclass
class RunState:
    run_id: str
    objective: str
    status: str = "planned"
    observations: list[dict[str, Any]] = field(default_factory=list)
    proposed_change: str | None = None
    approval_id: str | None = None
    result: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


class PolicyEngine:
    """Deny-by-default policy for registered tools and declared risk."""

    def __init__(self, allowed_tools: set[str] | None = None) -> None:
        self.allowed_tools = {"portfolio.read", "workspace.stage"} if allowed_tools is None else set(allowed_tools)

    def evaluate(self, request: ToolRequest, approval_id: str | None = None) -> PolicyDecision:
        if request.tool not in self.allowed_tools:
            return PolicyDecision(Decision.DENY, "tool is not allowlisted")
        if request.risk is Risk.READ:
            return PolicyDecision(Decision.ALLOW, "read-only tool is allowlisted")
        if request.risk in (Risk.WRITE, Risk.HIGH):
            if not approval_id or len(approval_id.strip()) < 8:
                return PolicyDecision(Decision.REQUIRE_APPROVAL, "valid human approval is required")
            return PolicyDecision(Decision.ALLOW, "human approval reference supplied")
        return PolicyDecision(Decision.DENY, "unknown risk classification")


class ToolRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, tuple[Risk, ToolHandler]] = {}

    def register(self, name: str, risk: Risk, handler: ToolHandler) -> None:
        if name in self._handlers:
            raise ValueError(f"duplicate tool: {name}")
        self._handlers[name] = (risk, handler)

    def execute(self, request: ToolRequest, policy: PolicyEngine, approval_id: str | None = None) -> dict[str, Any]:
        entry = self._handlers.get(request.tool)
        if entry is None:
            raise PermissionError("unregistered tool")
        declared_risk, handler = entry
        if declared_risk is not request.risk:
            raise PermissionError("requested risk does not match tool declaration")
        decision = policy.evaluate(request, approval_id)
        if decision.decision is not Decision.ALLOW:
            raise PermissionError(f"{decision.decision.value}: {decision.reason}")
        return handler(request.arguments)


class AgentControlPlane:
    """Small plan-observe-propose-approve-act-verify reference workflow."""

    def __init__(self, workspace: Path, approval_callback: Callable[[str], str | None] | None = None) -> None:
        self.workspace = workspace.resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.approval_callback = approval_callback or (lambda _change: None)
        self.policy = PolicyEngine()
        self.tools = ToolRegistry()
        self.tools.register("portfolio.read", Risk.READ, self._read_portfolio)
        self.tools.register("workspace.stage", Risk.WRITE, self._stage_change)

    def _read_portfolio(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {
            "portfolio": "BARI Agentic Engineering",
            "control_projects": ["07-human-agent-control-plane", "08-secure-tool-gateway", "18-harness-engineering-lab", "27-long-horizon-agents"],
            "evidence": "repository metadata fixture; no live GitHub API call",
        }

    def _stage_change(self, args: dict[str, Any]) -> dict[str, Any]:
        relative = Path(str(args.get("path", "")))
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("path must be a non-empty workspace-relative path")
        target = (self.workspace / relative).resolve()
        if not target.is_relative_to(self.workspace):
            raise ValueError("path escapes workspace")
        content = str(args.get("content", ""))
        encoded = content.encode("utf-8")
        if len(encoded) > 16_384:
            raise ValueError("staged artifact exceeds 16 KiB limit")
        digest = hashlib.sha256(encoded).hexdigest()
        if target.exists():
            if not target.is_file() or target.read_bytes() != encoded:
                raise FileExistsError("idempotency conflict: target already contains different content")
            return {"staged_path": str(relative), "sha256": digest, "bytes": len(encoded), "idempotent_replay": True}
        target.parent.mkdir(parents=True, exist_ok=True)
        target = (self.workspace / relative).resolve()
        if not target.is_relative_to(self.workspace):
            raise ValueError("path escapes workspace")
        if target.exists():
            if target.is_file() and target.read_bytes() == encoded:
                return {"staged_path": str(relative), "sha256": digest, "bytes": len(encoded), "idempotent_replay": True}
            raise FileExistsError("idempotency conflict: target already contains different content")
        temporary = target.with_name(target.name + ".tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.rename(target)
        finally:
            if temporary.exists():
                temporary.unlink()
        return {"staged_path": str(relative), "sha256": digest, "bytes": len(encoded), "idempotent_replay": False}

    @staticmethod
    def _event(state: RunState, event_type: str, **details: Any) -> None:
        state.events.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": event_type,
            **details,
        })

    def run(self, objective: str, run_id: str = "local-demo") -> RunState:
        if not objective.strip():
            raise ValueError("objective must not be empty")
        state = RunState(run_id=run_id, objective=objective)
        self._event(state, "run_started", objective=objective)
        state.status = "observing"
        read_request = ToolRequest("portfolio.read", {}, Risk.READ)
        observation = self.tools.execute(read_request, self.policy)
        state.observations.append(observation)
        self._event(state, "tool_executed", tool=read_request.tool, risk=read_request.risk.value)

        state.proposed_change = (
            "# Agent task proposal\n\n"
            f"Objective: {objective}\n"
            "Evidence: portfolio metadata fixture inspected.\n"
            "Next: human review before staging this proposal.\n"
        )
        self._event(state, "change_proposed", sha256=hashlib.sha256(state.proposed_change.encode()).hexdigest())

        state.status = "awaiting_approval"
        approval_id = self.approval_callback(state.proposed_change)
        if not approval_id:
            self._event(state, "approval_pending", action="workspace.stage")
            state.status = "blocked_pending_approval"
            state.result = {"decision": "BLOCK", "reason": "human approval not supplied; no write performed"}
            self._event(state, "run_finished", status=state.status)
            return state

        state.approval_id = approval_id
        self._event(state, "approval_recorded", approval_id=approval_id)
        write_request = ToolRequest(
            "workspace.stage",
            {"path": "staged/agent-proposal.md", "content": state.proposed_change},
            Risk.WRITE,
        )
        result = self.tools.execute(write_request, self.policy, approval_id=approval_id)
        state.result = {"decision": "ALLOW", **result}
        state.status = "staged"
        self._event(state, "tool_executed", tool=write_request.tool, risk=write_request.risk.value, approval_id=approval_id)
        self._event(state, "run_finished", status=state.status)
        return state

    @staticmethod
    def to_json(state: RunState) -> str:
        return json.dumps(asdict(state), indent=2, sort_keys=True)
