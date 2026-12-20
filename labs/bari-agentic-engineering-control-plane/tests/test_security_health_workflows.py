from datetime import datetime, timezone

import pytest

from bari_agentic_lab.workflows.security_alert_triage import SecurityAlert, triage_security_alert
from bari_agentic_lab.workflows.health_data_quality import HealthDataBatch, assess_health_data_quality


def test_wf05_critical_security_alert_requires_analyst_review_only():
    result = triage_security_alert(SecurityAlert(
        "ALERT-001", "SIEM", "critical", 0.95, 4,
        "2026-12-20T10:00:00Z", ("evidence://event-1",),
    ))
    assert result.disposition == "requires_security_analyst_review"
    assert result.review_required is True
    assert "no endpoint isolation" in result.action_boundary


def test_wf05_low_alert_can_be_queued_but_never_remediated():
    result = triage_security_alert(SecurityAlert(
        "ALERT-002", "EDR", "low", 0.4, 1,
        "2026-12-20T10:00:00Z", (),
    ))
    assert result.disposition == "ready_for_security_queue_review"
    assert result.review_required is False
    assert "no endpoint isolation" in result.action_boundary


def test_wf05_rejects_invalid_confidence_and_naive_timestamp():
    with pytest.raises(ValueError):
        triage_security_alert(SecurityAlert("A", "SIEM", "high", 1.2, 2, "2026-12-20T10:00:00Z", ()))
    with pytest.raises(ValueError):
        triage_security_alert(SecurityAlert("A", "SIEM", "high", 0.8, 2, "2026-12-20T10:00:00", ()))


def test_wf06_health_data_quality_flags_incomplete_and_stale_batches():
    result = assess_health_data_quality(
        HealthDataBatch(
            "BATCH-001", "DHIS2", 100, 94, 3,
            "2026-12-20T07:00:00Z",
            (("facility_id", 4), ("reporting_period", 2)),
        ),
        evaluated_at="2026-12-20T10:00:00Z",
    )
    assert result.status == "requires_data_steward_follow_up"
    assert result.completeness_pct == 94.0
    assert result.sync_age_minutes == 180.0
    assert result.missing_fields == ("facility_id", "reporting_period")
    assert "no patient diagnosis" in result.clinical_action_boundary


def test_wf06_healthy_batch_passes_operational_thresholds():
    result = assess_health_data_quality(
        HealthDataBatch("BATCH-002", "FHIR", 1000, 999, 0, "2026-12-20T09:50:00Z", ()),
        evaluated_at="2026-12-20T10:00:00Z",
    )
    assert result.status == "within_operational_thresholds"
    assert result.operational_follow_up_required is False


def test_wf06_rejects_inconsistent_counts_and_naive_timestamps():
    with pytest.raises(ValueError):
        assess_health_data_quality(
            HealthDataBatch("B", "FHIR", 10, 11, 0, "2026-12-20T09:00:00Z", ()),
            evaluated_at="2026-12-20T10:00:00Z",
        )
    with pytest.raises(ValueError):
        assess_health_data_quality(
            HealthDataBatch("B", "FHIR", 10, 10, 0, "2026-12-20T09:00:00", ()),
            evaluated_at="2026-12-20T10:00:00Z",
        )
