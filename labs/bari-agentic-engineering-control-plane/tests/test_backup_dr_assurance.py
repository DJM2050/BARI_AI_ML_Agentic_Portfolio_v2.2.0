import pytest

from bari_agentic_lab.workflows.backup_dr_assurance import (
    BackupDRRecord,
    assess_backup_dr,
)


def record(**overrides):
    values = {
        "system_id": "DC-CORE-01",
        "backup_age_hours": 2,
        "rpo_target_hours": 4,
        "restore_test_age_days": 20,
        "restore_test_max_age_days": 30,
        "observed_restore_duration_hours": 3,
        "rto_target_hours": 4,
        "backup_integrity": "verified",
        "encryption_enabled": True,
        "immutable_copy_enabled": True,
        "offsite_copy_enabled": True,
        "evidence_refs": ("evidence://backup-001", "evidence://restore-test-001"),
    }
    values.update(overrides)
    return BackupDRRecord(**values)


def test_wf11_complete_evidence_is_ready_only_for_human_review():
    result = assess_backup_dr(record())
    assert result.status == "ready_for_human_review"
    assert result.findings == ()
    assert result.human_review_required is True
    assert result.production_actions_taken is False
    assert result.evidence_count == 2


def test_wf11_rpo_rto_and_restore_test_boundaries_are_inclusive():
    result = assess_backup_dr(record(
        backup_age_hours=4,
        rpo_target_hours=4,
        restore_test_age_days=30,
        restore_test_max_age_days=30,
        observed_restore_duration_hours=4,
        rto_target_hours=4,
    ))
    assert result.status == "ready_for_human_review"


def test_wf11_failed_controls_route_to_recovery_review():
    result = assess_backup_dr(record(
        backup_age_hours=5,
        restore_test_age_days=31,
        observed_restore_duration_hours=5,
        backup_integrity="failed",
        encryption_enabled=False,
        immutable_copy_enabled=False,
        offsite_copy_enabled=False,
    ))
    assert result.status == "requires_recovery_review"
    assert set(result.findings) == {
        "backup_age_exceeds_rpo", "restore_test_overdue",
        "restore_duration_exceeds_rto", "backup_integrity_not_verified",
        "backup_encryption_missing", "immutable_copy_missing", "offsite_copy_missing",
    }
    assert result.production_actions_taken is False


def test_wf11_missing_evidence_blocks_even_when_controls_pass():
    result = assess_backup_dr(record(evidence_refs=()))
    assert result.status == "blocked_missing_evidence"
    assert result.findings == ("evidence_reference_missing",)


@pytest.mark.parametrize(
    "field,value",
    [
        ("backup_age_hours", -1),
        ("rpo_target_hours", 0),
        ("restore_test_age_days", float("nan")),
        ("rto_target_hours", float("inf")),
        ("backup_integrity", "maybe"),
        ("backup_integrity", []),
        ("encryption_enabled", "yes"),
        ("immutable_copy_enabled", 1),
        ("evidence_refs", ("same", "same")),
        ("evidence_refs", ("",)),
    ],
)
def test_wf11_rejects_invalid_or_ambiguous_evidence(field, value):
    with pytest.raises(ValueError):
        assess_backup_dr(record(**{field: value}))


def test_wf11_rejects_invalid_system_id():
    with pytest.raises(ValueError):
        assess_backup_dr(record(system_id="../production"))
