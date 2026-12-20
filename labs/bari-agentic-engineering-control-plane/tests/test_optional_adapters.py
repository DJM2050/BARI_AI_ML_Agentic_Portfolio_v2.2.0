import pytest


def test_langgraph_adapter_runs_approval_gate():
    pytest.importorskip("langgraph")
    from bari_agentic_lab.adapters.langgraph_adapter import build_graph

    graph = build_graph()
    blocked = graph.invoke({"objective": "Review a change"})
    assert blocked["status"] == "blocked_pending_approval"

    approved = graph.invoke({"objective": "Review a change", "approval_id": "APPROVAL-123"})
    assert approved["status"] == "approved"


def test_mcp_adapter_registers_read_only_server():
    pytest.importorskip("mcp")
    from bari_agentic_lab.adapters.mcp_server import create_server

    server = create_server()
    assert server is not None
