from ai_native_portfolio.control_plane import ControlPlane, Mission


def test_full_verified_flow():
    cp = ControlPlane(lambda x: f"artifact:{x}", lambda x: True, lambda x: True, lambda x: True)
    result = cp.run(Mission("fix validation"))
    assert result.artifact
    assert [t.stage for t in result.traces] == ["planner","coder","tester","critic","verifier"]


def test_stops_on_failed_test():
    cp = ControlPlane(lambda x: "bad", lambda x: False, lambda x: True, lambda x: True)
    result = cp.run(Mission("fix"))
    assert result.artifact == ""
    assert result.traces[-1].status == "failed"

def test_stops_on_critic_rejection():
    cp = ControlPlane(lambda x: "candidate", lambda x: True, lambda x: False, lambda x: True)
    result = cp.run(Mission("fix"))
    assert result.traces[-1].stage == "critic"
    assert result.traces[-1].status == "failed"


def test_stops_on_verifier_rejection():
    cp = ControlPlane(lambda x: "candidate", lambda x: True, lambda x: True, lambda x: False)
    result = cp.run(Mission("fix"))
    assert result.traces[-1].stage == "verifier"
    assert result.traces[-1].status == "failed"
