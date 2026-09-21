from ai_native_portfolio.virtual_office_os import OfficeTask, OfficeWorker, VirtualOfficeOS


def office():
    os = VirtualOfficeOS()
    os.register(OfficeWorker("agent-analyst", "agent", {"analysis"}, 2))
    os.register(OfficeWorker("human-lead", "human", {"analysis", "approval"}, 5))
    return os


def test_low_risk_work_prefers_agent():
    assert office().route(OfficeTask("t1", "prepare analysis", "analysis", 1)) == "agent-analyst"


def test_high_risk_work_prefers_human():
    assert office().route(OfficeTask("t2", "approve material change", "analysis", 4)) == "human-lead"


def test_handoff_preserves_context_and_acceptance_criteria():
    os = office(); task = OfficeTask("t3", "review proposal", "analysis", 2, ["ADR-7", "metric baseline"])
    h = os.handoff(task, "agent-analyst", "human-lead", ["evidence cited", "risk accepted"])
    assert h.context == ["ADR-7", "metric baseline"]
    assert "risk accepted" in h.acceptance_criteria


def test_invalid_worker_no_route_and_unknown_handoff():
    os = VirtualOfficeOS()
    try:
        os.register(OfficeWorker("x", "bot", {"x"}, 1))
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
    os = office()
    assert os.route(OfficeTask("x", "none", "missing", 1)) is None
    try:
        os.handoff(OfficeTask("x", "none", "analysis", 1), "missing", "human-lead", [])
    except ValueError:
        pass
    else:
        raise AssertionError("expected unknown worker")
