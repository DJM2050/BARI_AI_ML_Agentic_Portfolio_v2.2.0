"""Optional LangGraph adapter for the BARI approval-gated workflow.

Install with: pip install -e '.[langgraph]'
"""
from __future__ import annotations

from typing import TypedDict, Any


class AgentState(TypedDict, total=False):
    objective: str
    observation: dict[str, Any]
    proposal: str
    approval_id: str | None
    status: str


def build_graph():
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError("LangGraph adapter requires the optional 'langgraph' extra") from exc

    def observe(state: AgentState) -> AgentState:
        return {
            "observation": {
                "portfolio": "BARI Agentic Engineering",
                "evidence": "local fixture; no external API access",
            },
            "status": "observed",
        }

    def propose(state: AgentState) -> AgentState:
        objective = state.get("objective", "").strip()
        if not objective:
            return {"status": "invalid_objective"}
        return {
            "proposal": f"Proposed task: {objective}\nHuman approval is required before any write.",
            "status": "awaiting_approval",
        }

    def approval_gate(state: AgentState) -> AgentState:
        if not state.get("approval_id"):
            return {"status": "blocked_pending_approval"}
        return {"status": "approved"}

    graph = StateGraph(AgentState)
    graph.add_node("observe", observe)
    graph.add_node("propose", propose)
    graph.add_node("approval_gate", approval_gate)
    graph.add_edge(START, "observe")
    graph.add_edge("observe", "propose")
    graph.add_edge("propose", "approval_gate")
    graph.add_conditional_edges(
        "approval_gate",
        lambda state: "end",
        {"end": END},
    )
    return graph.compile()
