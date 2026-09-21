from __future__ import annotations

from pathlib import Path

from .models import Risk, ToolDecision, ToolRequest


class PolicyEngine:
    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()
        self.denied_tools = {"shell.rm_rf", "network.exfiltrate", "secrets.dump"}

    def authorize(self, request: ToolRequest) -> ToolDecision:
        if request.tool in self.denied_tools:
            return ToolDecision(False, "Tool is explicitly denied by policy")
        if request.risk in {Risk.HIGH, Risk.CRITICAL}:
            return ToolDecision(False, "High-risk action requires human approval", True)
        if request.tool.startswith("file.") and "path" in request.args:
            target = (self.workspace / request.args["path"]).resolve()
            if target != self.workspace and self.workspace not in target.parents:
                return ToolDecision(False, "Path escapes approved workspace")
        return ToolDecision(True, "Policy checks passed")


class ToolGateway:
    def __init__(self, policy: PolicyEngine):
        self.policy = policy
        self.audit: list[tuple[ToolRequest, ToolDecision]] = []

    def execute(self, request: ToolRequest) -> str:
        decision = self.policy.authorize(request)
        self.audit.append((request, decision))
        if not decision.allowed:
            raise PermissionError(decision.reason)
        if request.tool == "file.read":
            target = (self.policy.workspace / request.args["path"]).resolve()
            return target.read_text(encoding="utf-8")
        return "simulated-success"
