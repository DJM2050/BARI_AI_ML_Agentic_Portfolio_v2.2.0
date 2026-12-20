"""WF-06: digital-health operational data-quality triage (not clinical decision support)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class HealthDataBatch:
    batch_id: str
    source_system: str
    records_received: int
    records_valid: int
    duplicate_records: int
    last_sync_at: str
    required_field_missing_counts: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class HealthDataQuality:
    batch_id: str
    completeness_pct: float
    duplicate_pct: float
    sync_age_minutes: float
    missing_fields: tuple[str, ...]
    status: str
    operational_follow_up_required: bool
    clinical_action_boundary: str


def assess_health_data_quality(batch: HealthDataBatch, *, evaluated_at: str) -> HealthDataQuality:
    if not isinstance(batch.batch_id, str) or not batch.batch_id.strip() or len(batch.batch_id) > 96:
        raise ValueError("batch_id must contain 1-96 characters")
    if not isinstance(batch.source_system, str) or not batch.source_system.strip() or len(batch.source_system) > 80:
        raise ValueError("source_system must be a non-empty bounded identifier")
    counts = (batch.records_received, batch.records_valid, batch.duplicate_records)
    if any(type(value) is not int or value < 0 for value in counts):
        raise ValueError("record counts must be non-negative integers")
    if batch.records_received == 0 or batch.records_valid > batch.records_received or batch.duplicate_records > batch.records_received:
        raise ValueError("record counts are inconsistent")
    try:
        last_sync = datetime.fromisoformat(batch.last_sync_at.replace("Z", "+00:00"))
        evaluated = datetime.fromisoformat(evaluated_at.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("sync and evaluation times must be ISO-8601 timestamps") from exc
    if last_sync.tzinfo is None or evaluated.tzinfo is None or evaluated < last_sync:
        raise ValueError("timestamps must be timezone-aware and evaluation cannot precede last sync")
    if not isinstance(batch.required_field_missing_counts, tuple) or len(batch.required_field_missing_counts) > 40:
        raise ValueError("required_field_missing_counts must be a bounded tuple")
    missing: list[str] = []
    for field, count in batch.required_field_missing_counts:
        if not isinstance(field, str) or not field.strip() or type(count) is not int or not 0 <= count <= batch.records_received:
            raise ValueError("required field missing-count entry is invalid")
        if count:
            missing.append(field)
    completeness = 100.0 * batch.records_valid / batch.records_received
    duplicate_pct = 100.0 * batch.duplicate_records / batch.records_received
    sync_age = (evaluated - last_sync).total_seconds() / 60.0
    follow_up = completeness < 98.0 or duplicate_pct > 1.0 or sync_age > 120 or bool(missing)
    status = "requires_data_steward_follow_up" if follow_up else "within_operational_thresholds"
    return HealthDataQuality(
        batch_id=batch.batch_id,
        completeness_pct=round(completeness, 2),
        duplicate_pct=round(duplicate_pct, 2),
        sync_age_minutes=round(sync_age, 2),
        missing_fields=tuple(sorted(set(missing))),
        status=status,
        operational_follow_up_required=follow_up,
        clinical_action_boundary="operational_data_quality_only; no patient diagnosis, treatment or clinical decision was made",
    )
