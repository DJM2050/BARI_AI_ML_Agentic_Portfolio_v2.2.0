"""Durable checkpoint wrapper for the local agent control-plane lab.

This module adds sequential checkpoint/recovery semantics around the deterministic
runtime. It is not a distributed queue or concurrent-worker coordination system.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import re

from .runtime import AgentControlPlane, Risk, RunState, ToolRequest


class DurableAgentControlPlane:
    """Persist run state and resume only at the pending human-approval boundary."""

    _RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$")
    _MAX_CHECKPOINT_BYTES = 1_000_000

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.runtime = AgentControlPlane(self.workspace)

    def _path(self, run_id: str) -> Path:
        if not isinstance(run_id, str) or not self._RUN_ID.fullmatch(run_id):
            raise ValueError("run_id must contain 1-48 letters, digits, underscores or hyphens")
        directory = self.workspace / "checkpoints"
        directory.mkdir(parents=True, exist_ok=True)
        resolved_dir = directory.resolve()
        path = (resolved_dir / f"{run_id}.json").resolve()
        if not path.is_relative_to(resolved_dir):
            raise ValueError("checkpoint path escapes checkpoint directory")
        return path

    def _save(self, state: RunState) -> None:
        path = self._path(state.run_id)
        payload = json.dumps(asdict(state), indent=2, sort_keys=True).encode("utf-8")
        if len(payload) > self._MAX_CHECKPOINT_BYTES:
            raise ValueError("checkpoint exceeds 1 MB limit")
        temporary = path.with_name(path.name + ".tmp")
        try:
            with temporary.open("wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def _load(self, run_id: str) -> RunState:
        path = self._path(run_id)
        if not path.is_file():
            raise FileNotFoundError(f"checkpoint not found: {run_id}")
        raw = path.read_bytes()
        if len(raw) > self._MAX_CHECKPOINT_BYTES:
            raise ValueError("checkpoint exceeds 1 MB limit")
        try:
            data = json.loads(raw)
            fields = {"run_id", "objective", "status", "observations", "proposed_change", "approval_id", "result", "events"}
            if not isinstance(data, dict) or set(data) != fields or data["run_id"] != run_id:
                raise ValueError("checkpoint schema or run identity is invalid")
            if not isinstance(data["objective"], str) or not data["objective"].strip():
                raise ValueError("checkpoint objective is invalid")
            if data["status"] not in {"planned", "observing", "awaiting_approval", "blocked_pending_approval", "staged"}:
                raise ValueError("checkpoint status is invalid")
            if not all(isinstance(data[k], list) for k in ("observations", "events")):
                raise ValueError("checkpoint event or observation data is invalid")
            if not isinstance(data["result"], dict):
                raise ValueError("checkpoint result is invalid")
            if data["proposed_change"] is not None and not isinstance(data["proposed_change"], str):
                raise ValueError("checkpoint proposal is invalid")
            if data["approval_id"] is not None and not isinstance(data["approval_id"], str):
                raise ValueError("checkpoint approval reference is invalid")
            return RunState(**data)
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("checkpoint is malformed") from exc

    def run(self, objective: str, run_id: str, approval_id: str | None = None) -> RunState:
        path = self._path(run_id)
        if path.exists():
            raise FileExistsError(f"run already exists; use resume(): {run_id}")
        # The underlying runtime is deliberately run without approval first.
        # Thus the durable record is committed before any write can occur.
        state = self.runtime.run(objective, run_id=run_id)
        self._save(state)
        return self.resume(run_id, approval_id) if approval_id else state

    def resume(self, run_id: str, approval_id: str | None = None) -> RunState:
        """Resume a blocked run with a new explicit approval; completed runs are no-ops."""
        state = self._load(run_id)
        if state.status == "staged":
            return state
        if state.status != "blocked_pending_approval":
            raise ValueError(f"run cannot resume from status: {state.status}")
        if not approval_id:
            return state
        if len(approval_id.strip()) < 8:
            raise ValueError("approval reference must contain at least eight non-space characters")
        if not state.proposed_change:
            raise ValueError("checkpoint has no proposed change")
        relative = f"staged/{run_id}/agent-proposal.md"
        request = ToolRequest(
            "workspace.stage",
            {"path": relative, "content": state.proposed_change},
            Risk.WRITE,
        )
        result = self.runtime.tools.execute(request, self.runtime.policy, approval_id=approval_id)
        state.approval_id = approval_id
        state.result = {"decision": "ALLOW", **result}
        state.status = "staged"
        self.runtime._event(state, "approval_recorded_on_resume", approval_id=approval_id)
        self.runtime._event(state, "tool_executed", tool=request.tool, risk=request.risk.value, approval_id=approval_id)
        self.runtime._event(state, "run_finished", status=state.status)
        self._save(state)
        return state

    @staticmethod
    def idempotency_key(state: RunState) -> str:
        """Stable key for the logical proposal, independent of retry count."""
        material = f"{state.run_id}\0{state.objective}\0{state.proposed_change or ''}"
        return hashlib.sha256(material.encode("utf-8")).hexdigest()
