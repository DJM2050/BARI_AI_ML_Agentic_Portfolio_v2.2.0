import pytest

from bari_agentic_lab.workflows.change_governance import ChangeRequest, assess_change


def change(**overrides):
    values = {
        "request_id": "CHG-100",
        "environment": "production",
        "impact": "high",
        "planned_start": "2026-12-21T20:00:00+03:00",
        "planned_end": "2026-12-21T21:00:00+03:00",
        "owner": "network-change-owner",
        "rollback_plan": "Restore the previous approved configuration and verify service health.",
        "test_evidence": ("evidence://test-report-1",),
        "customer_impact": True,
    }
    values.update(overrides)
    return ChangeRequest(**values)


def test_wf02_production_change_requires_approval_and_never_executes():
    result = assess_change(change())
    assert result.risk == "high"
    assert result.status == "pending_human_approval"
    assert result.approval_required is True
    assert result.execution_allowed is False


def test_wf02_missing_rollback_or_test_evidence_blocks_review():
    result = assess_change(change(rollback_plan="", test_evidence=()))
    assert result.status == "blocked_missing_controls"
    assert set(result.missing_controls) == {"rollback_plan", "test_evidence"}
    assert result.execution_allowed is False


def test_wf02_low_risk_nonproduction_change_can_enter_review_not_execute():
    result = assess_change(
        change(
            environment="staging",
            impact="low",
            customer_impact=False,
        )
    )
    assert result.status == "ready_for_change_review"
    assert result.approval_required is False
    assert result.execution_allowed is False


def test_wf02_rejects_invalid_or_naive_change_windows():
    with pytest.raises(ValueError):
        assess_change(change(planned_start="2026-12-21T20:00:00", planned_end="2026-12-21T21:00:00"))
    with pytest.raises(ValueError):
        assess_change(change(planned_start="2026-12-21T21:00:00+03:00", planned_end="2026-12-21T20:00:00+03:00"))
