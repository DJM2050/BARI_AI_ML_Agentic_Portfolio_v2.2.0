from ai_native_portfolio.self_healing import Action, ServiceSignal, diagnose


def test_recent_bad_deploy_requires_human_rollback():
    r = diagnose(ServiceSignal(.3, 900, True, 0))
    assert r.action == Action.ROLLBACK
    assert not r.automatic


def test_retry_budget_is_bounded():
    r = diagnose(ServiceSignal(.12, 500, False, 2))
    assert r.action == Action.ESCALATE

def test_transient_failure_can_retry_automatically():
    r = diagnose(ServiceSignal(.12, 500, False, 0))
    assert r.action == Action.RETRY and r.automatic


def test_latency_degradation_proposes_restart():
    r = diagnose(ServiceSignal(.01, 2500, False, 0))
    assert r.action == Action.RESTART and not r.automatic


def test_healthy_service_needs_no_action():
    r = diagnose(ServiceSignal(.01, 300, False, 0))
    assert r.action == Action.NONE
