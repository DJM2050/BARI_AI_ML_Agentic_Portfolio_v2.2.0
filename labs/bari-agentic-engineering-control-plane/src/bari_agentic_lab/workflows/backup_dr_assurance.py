"""WF-11: backup and disaster-recovery assurance evidence preflight.

This workflow evaluates supplied metadata only. It never starts backups,
restores, failovers, deletes recovery points or changes production systems.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import re


_SYSTEM_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_INTEGRITY_STATES = {"verified", "failed", "unknown"}


@dataclass(frozen=True)
class BackupDRRecord:
    system_id: str
    backup_age_hours: float
    rpo_target_hours: float
    restore_test_age_days: float
    restore_test_max_age_days: float
    observed_restore_duration_hours: float
    rto_target_hours: float
    backup_integrity: str
    encryption_enabled: bool
    immutable_copy_enabled: bool
    offsite_copy_enabled: bool
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class BackupDRAssessment:
    system_id: str
    status: str
    findings: tuple[str, ...]
    human_review_required: bool
    evidence_count: int
    production_actions_taken: bool = False


def _bounded_number(name: str, value: float, *, allow_zero: bool = True) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if value < 0 or (not allow_zero and value == 0):
        raise ValueError(f"{name} is outside the allowed range")


def assess_backup_dr(record: BackupDRRecord) -> BackupDRAssessment:
    """Compare backup/restore evidence with declared RPO/RTO and resilience controls."""
    if not isinstance(record.system_id, str) or not _SYSTEM_ID.fullmatch(record.system_id):
        raise ValueError("system_id is invalid")
    for name in (
        "backup_age_hours", "rpo_target_hours", "restore_test_age_days",
        "restore_test_max_age_days", "observed_restore_duration_hours", "rto_target_hours",
    ):
        _bounded_number(name, getattr(record, name), allow_zero=name not in {"rpo_target_hours", "rto_target_hours"})
    if not isinstance(record.backup_integrity, str) or record.backup_integrity not in _INTEGRITY_STATES:
        raise ValueError("backup_integrity must be verified, failed or unknown")
    for name in ("encryption_enabled", "immutable_copy_enabled", "offsite_copy_enabled"):
        if type(getattr(record, name)) is not bool:
            raise ValueError(f"{name} must be a boolean")
    refs = record.evidence_refs
    if not isinstance(refs, tuple) or len(refs) > 50:
        raise ValueError("evidence_refs must be a tuple containing at most 50 references")
    if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 256 for ref in refs):
        raise ValueError("evidence_refs must contain bounded non-empty references")
    if len(set(refs)) != len(refs):
        raise ValueError("evidence_refs contains duplicates")

    findings: list[str] = []
    if record.backup_age_hours > record.rpo_target_hours:
        findings.append("backup_age_exceeds_rpo")
    if record.restore_test_age_days > record.restore_test_max_age_days:
        findings.append("restore_test_overdue")
    if record.observed_restore_duration_hours > record.rto_target_hours:
        findings.append("restore_duration_exceeds_rto")
    if record.backup_integrity != "verified":
        findings.append("backup_integrity_not_verified")
    if not record.encryption_enabled:
        findings.append("backup_encryption_missing")
    if not record.immutable_copy_enabled:
        findings.append("immutable_copy_missing")
    if not record.offsite_copy_enabled:
        findings.append("offsite_copy_missing")

    if not refs:
        status = "blocked_missing_evidence"
        findings.append("evidence_reference_missing")
    elif findings:
        status = "requires_recovery_review"
    else:
        status = "ready_for_human_review"

    return BackupDRAssessment(
        system_id=record.system_id,
        status=status,
        findings=tuple(findings),
        human_review_required=True,
        evidence_count=len(refs),
        production_actions_taken=False,
    )
