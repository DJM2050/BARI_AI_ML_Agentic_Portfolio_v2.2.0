from ai_native_portfolio.agentic_enterprise_os import (
    AgenticEnterpriseOS, AutonomyLevel, AuthorityEnvelope, DigitalWorker, WorkRequest
)


def worker(max_side_effect="operational_reversible", autonomy=AutonomyLevel.A3):
    return DigitalWorker(
        "agent-1", "agent", {"reconciliation"}, autonomy,
        AuthorityEnvelope({"recon.read", "recon.update"}, max_side_effect, 10.0, {"ET"}),
    )


def test_authority_allows_bounded_reversible_action():
    os = AgenticEnterpriseOS(); os.register(worker())
    d = os.authorize("agent-1", WorkRequest("w1", "reconciliation", "ET", "recon.update", "operational_reversible", 2))
    assert d.allowed and not d.requires_human_approval


def test_material_action_requires_human_boundary():
    os = AgenticEnterpriseOS(); os.register(worker("material_financial", AutonomyLevel.A3))
    req = WorkRequest("w2", "reconciliation", "ET", "recon.update", "material_financial", 2)
    assert os.run_cycle("agent-1", req, lambda x: x, lambda x: x, lambda x: "settle", lambda x: x, lambda x: True)["status"] == "approval_required"


def test_run_cycle_verifies_and_audits():
    os = AgenticEnterpriseOS(); os.register(worker())
    req = WorkRequest("w3", "reconciliation", "ET", "recon.update", "operational_reversible", 2)
    result = os.run_cycle("agent-1", req, lambda x: {"case": x.task_id}, lambda x: x, lambda x: "update", lambda x: "ok", lambda x: x == "ok")
    assert result["status"] == "verified"
    assert os.audit[-1]["task_id"] == "w3"


def test_authority_denials_and_invalid_registration():
    os = AgenticEnterpriseOS()
    try:
        os.register(DigitalWorker("x", "bot", set(), AutonomyLevel.A0, AuthorityEnvelope()))
    except ValueError:
        pass
    else:
        raise AssertionError("expected invalid worker type")
    os.register(worker())
    checks = [
        ("missing", WorkRequest("x", "reconciliation", "ET", "recon.update"), "worker_not_active"),
        ("agent-1", WorkRequest("x", "other", "ET", "recon.update"), "skill_not_authorized"),
        ("agent-1", WorkRequest("x", "reconciliation", "KE", "recon.update"), "country_not_authorized"),
        ("agent-1", WorkRequest("x", "reconciliation", "ET", "other"), "tool_not_authorized"),
        ("agent-1", WorkRequest("x", "reconciliation", "ET", "recon.update", "unknown"), "unknown_side_effect"),
        ("agent-1", WorkRequest("x", "reconciliation", "ET", "recon.update", "material_financial"), "side_effect_exceeds_authority"),
        ("agent-1", WorkRequest("x", "reconciliation", "ET", "recon.update", "none", 11), "cost_budget_exceeded"),
    ]
    for wid, req, reason in checks:
        assert os.authorize(wid, req).reason == reason
    blocked = os.run_cycle("agent-1", WorkRequest("x", "other", "ET", "recon.update"), lambda x:x, lambda x:x, lambda x:x, lambda x:x, lambda x:True)
    assert blocked["status"] == "blocked"


def test_low_autonomy_cannot_execute_material_action_and_verification_can_fail():
    os = AgenticEnterpriseOS(); os.register(worker("material_financial", AutonomyLevel.A2))
    d = os.authorize("agent-1", WorkRequest("m", "reconciliation", "ET", "recon.update", "material_financial", 1))
    assert not d.allowed and d.requires_human_approval
    os2 = AgenticEnterpriseOS(); os2.register(worker())
    result = os2.run_cycle("agent-1", WorkRequest("v", "reconciliation", "ET", "recon.update", "none", 1), lambda x:x, lambda x:x, lambda x:"d", lambda x:"bad", lambda x:False)
    assert result["status"] == "verification_failed"
