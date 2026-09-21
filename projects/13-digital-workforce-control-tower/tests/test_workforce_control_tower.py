from ai_native_portfolio.workforce_control_tower import WorkforceControlTower, WorkerProfile, WorkUnit


def test_assignment_respects_skill_country_side_effect_and_capacity():
    tower = WorkforceControlTower()
    tower.register(WorkerProfile("agent", "agent", {"recon"}, {"ET"}, {"none"}, 1))
    assert tower.assign(WorkUnit("w1", "recon", "ET", "none")).worker_id == "agent"
    assert tower.assign(WorkUnit("w2", "recon", "ET", "none")).status == "unassigned"


def test_unauthorized_side_effect_is_not_assigned():
    tower = WorkforceControlTower()
    tower.register(WorkerProfile("agent", "agent", {"recon"}, {"ET"}, {"none"}, 1))
    result = tower.assign(WorkUnit("w", "recon", "ET", "material_financial"))
    assert result.reason == "no_authorized_capacity"


def test_release_reduces_utilization():
    tower = WorkforceControlTower()
    tower.register(WorkerProfile("human", "human", {"ops"}, set(), {"none"}, 2))
    tower.assign(WorkUnit("w", "ops", "KE", "none"))
    assert tower.utilization()["human"] == 0.5
    tower.release("human")
    assert tower.utilization()["human"] == 0.0


def test_invalid_worker_capacity_and_type_are_rejected():
    tower = WorkforceControlTower()
    for w in [
        WorkerProfile("x", "agent", set(), set(), set(), 0),
        WorkerProfile("y", "bot", set(), set(), set(), 1),
    ]:
        try:
            tower.register(w)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")
