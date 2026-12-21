"""WF-10: read-only UiPath queue lifecycle assessment.

Polling is observational only. It never retries, starts, abandons, deletes or
requeues a Robot job. Unknown or mismatched remote state is routed to review.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class UiPathQueueAssessment:
    queue_item_id: int
    reference: str
    remote_status: str
    bari_status: str
    next_action: str
    terminal: bool
    automatic_retry_allowed: bool
    output_exposed: bool = False


_STATUS_MAP = {
    "new": ("queued", "monitor"),
    "inprogress": ("running", "monitor"),
    "pending": ("queued", "monitor"),
    "successful": ("completed", "record_completion"),
    "failed": ("failed_pending_review", "human_review"),
    "abandoned": ("abandoned_pending_review", "human_review"),
    "retried": ("retry_pending_review", "human_review"),
    "deleted": ("deleted_pending_review", "human_review"),
}


def assess_uipath_queue_item(
    client: Any,
    *,
    queue_item_id: int,
    expected_reference: str,
) -> UiPathQueueAssessment:
    """Read and classify one queue item without exposing payload or result data."""
    if type(queue_item_id) is not int or queue_item_id <= 0:
        raise ValueError("queue_item_id must be a positive integer")
    if not isinstance(expected_reference, str) or not expected_reference.strip() or len(expected_reference) > 128:
        raise ValueError("expected_reference must be a bounded non-empty value")

    item = client.get_queue_item(queue_item_id)
    if not isinstance(item, dict):
        raise ValueError("UiPath queue item response must be an object")

    remote_id = item.get("Id")
    reference = item.get("Reference")
    raw_status = item.get("Status")
    if type(remote_id) is not int or remote_id != queue_item_id:
        return UiPathQueueAssessment(
            queue_item_id, expected_reference, "unknown",
            "blocked_pending_review", "verify_remote_identity", False, False,
        )
    if not isinstance(reference, str) or reference != expected_reference:
        return UiPathQueueAssessment(
            queue_item_id, expected_reference, "reference_mismatch",
            "blocked_pending_review", "verify_remote_identity", False, False,
        )
    if not isinstance(raw_status, str) or not raw_status.strip():
        return UiPathQueueAssessment(
            queue_item_id, expected_reference, "unknown",
            "blocked_pending_review", "human_review", False, False,
        )

    normalized = raw_status.replace("_", "").replace(" ", "").lower()
    mapped = _STATUS_MAP.get(normalized)
    if mapped is None:
        return UiPathQueueAssessment(
            queue_item_id, expected_reference, "unknown",
            "blocked_pending_review", "human_review", False, False,
        )

    bari_status, next_action = mapped
    terminal = normalized in {"successful", "failed", "abandoned", "retried", "deleted"}
    return UiPathQueueAssessment(
        queue_item_id=queue_item_id,
        reference=expected_reference,
        remote_status=raw_status,
        bari_status=bari_status,
        next_action=next_action,
        terminal=terminal,
        automatic_retry_allowed=False,
        output_exposed=False,
    )
