from pathlib import Path
import pytest
from ai_native_portfolio.models import Risk, ToolRequest
from ai_native_portfolio.secure_tool_gateway import PolicyEngine, ToolGateway


def test_denies_workspace_escape(tmp_path: Path):
    p = PolicyEngine(tmp_path)
    d = p.authorize(ToolRequest("file.read", {"path": "../secret.txt"}))
    assert not d.allowed


def test_high_risk_requires_human(tmp_path: Path):
    p = PolicyEngine(tmp_path)
    d = p.authorize(ToolRequest("file.write", {"path": "x"}, risk=Risk.HIGH))
    assert not d.allowed and d.requires_human_approval


def test_reads_allowed_file_and_audits(tmp_path: Path):
    (tmp_path / "x.txt").write_text("safe", encoding="utf-8")
    g = ToolGateway(PolicyEngine(tmp_path))
    assert g.execute(ToolRequest("file.read", {"path": "x.txt"})) == "safe"
    assert len(g.audit) == 1


def test_denied_tool_raises(tmp_path: Path):
    g = ToolGateway(PolicyEngine(tmp_path))
    with pytest.raises(PermissionError):
        g.execute(ToolRequest("secrets.dump", {}))

def test_permitted_simulated_tool(tmp_path: Path):
    g = ToolGateway(PolicyEngine(tmp_path))
    assert g.execute(ToolRequest("db.query", {"query": "select 1"})) == "simulated-success"
