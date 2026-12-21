"""WF-09: document-intake and UiPath processing preflight; never reads or moves files."""
from __future__ import annotations

from dataclasses import dataclass
import re


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/csv",
    "image/png",
    "image/jpeg",
}
_ALLOWED_OPERATIONS = {"extract", "classify", "reconcile", "archive"}
_ALLOWED_SENSITIVITY = {"public", "internal", "confidential", "restricted"}


@dataclass(frozen=True)
class DocumentSubmission:
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    source_system: str
    sensitivity: str
    contains_personal_data: bool
    requested_operation: str


@dataclass(frozen=True)
class DocumentAssessment:
    document_id: str
    status: str
    blockers: tuple[str, ...]
    approval_required: bool
    uipath_queue_candidate: bool
    content_inspected: bool
    document_sha256: str
    action_boundary: str


def assess_document(submission: DocumentSubmission, *, max_size_bytes: int = 25_000_000) -> DocumentAssessment:
    """Validate intake metadata and decide whether human review is required.

    This preflight does not open, parse, OCR, transmit, store, or process the
    submitted document. A UiPath queue item may only be created by a separate
    adapter call after BARI approval has been verified.
    """
    if not isinstance(submission, DocumentSubmission):
        raise ValueError("submission must be a DocumentSubmission record")
    if not isinstance(submission.document_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", submission.document_id):
        raise ValueError("document_id must be a bounded identifier")
    if not isinstance(submission.filename, str) or not submission.filename.strip() or len(submission.filename) > 255:
        raise ValueError("filename must be a non-empty bounded name")
    if "/" in submission.filename or "\\" in submission.filename or submission.filename in {".", ".."}:
        raise ValueError("filename must not contain path components")
    if submission.media_type not in _ALLOWED_TYPES:
        raise ValueError("media_type is not supported")
    if type(submission.size_bytes) is not int or not 1 <= submission.size_bytes <= max_size_bytes:
        raise ValueError("size_bytes must be within the configured positive size limit")
    if not isinstance(submission.sha256, str) or not _SHA256.fullmatch(submission.sha256):
        raise ValueError("sha256 must be a 64-character lowercase digest")
    if not isinstance(submission.source_system, str) or not submission.source_system.strip() or len(submission.source_system) > 100:
        raise ValueError("source_system must be a non-empty bounded identifier")
    if submission.sensitivity not in _ALLOWED_SENSITIVITY:
        raise ValueError("sensitivity is not supported")
    if type(submission.contains_personal_data) is not bool:
        raise ValueError("contains_personal_data must be boolean")
    if submission.requested_operation not in _ALLOWED_OPERATIONS:
        raise ValueError("requested_operation is not supported")

    blockers: list[str] = []
    if submission.sensitivity == "restricted":
        blockers.append("restricted_data_requires_privacy_officer_review")
    if submission.contains_personal_data:
        blockers.append("personal_data_requires_privacy_review")
    if submission.sensitivity == "confidential":
        blockers.append("confidential_data_requires_data_owner_review")

    return DocumentAssessment(
        document_id=submission.document_id,
        status="blocked_pending_review" if blockers else "ready_for_approval",
        blockers=tuple(blockers),
        approval_required=True,
        uipath_queue_candidate=not blockers,
        content_inspected=False,
        document_sha256=submission.sha256,
        action_boundary=(
            "Metadata-only intake preflight. No document content was opened, "
            "OCR'd, transmitted, archived or modified. UiPath submission and "
            "Robot execution require separate BARI approval and downstream controls."
        ),
    )


def enqueue_approved_document(
    assessment: DocumentAssessment,
    submission: DocumentSubmission,
    *,
    uipath_client,
    queue_name: str,
    approval_id: str | None,
):
    """Submit metadata to a UiPath queue after eligibility and BARI approval.

    The UiPath client independently verifies approval for the exact
    queue/reference scope before making its network request. No document
    bytes or extracted content are included in SpecificContent.
    """
    if not isinstance(assessment, DocumentAssessment) or not isinstance(submission, DocumentSubmission):
        raise ValueError("assessment and submission must be validated document records")
    if assessment.document_id != submission.document_id or assessment.document_sha256 != submission.sha256:
        raise ValueError("assessment does not match the submitted document")
    if assessment.status != "ready_for_approval" or not assessment.uipath_queue_candidate:
        raise PermissionError("document is not eligible for UiPath queue submission")
    if not approval_id:
        raise PermissionError("BARI approval is required before UiPath queue submission")

    return uipath_client.add_queue_item(
        queue_name=queue_name,
        reference=submission.document_id,
        specific_content={
            "documentId": submission.document_id,
            "filename": submission.filename,
            "mediaType": submission.media_type,
            "sizeBytes": submission.size_bytes,
            "sha256": submission.sha256,
            "sourceSystem": submission.source_system,
            "requestedOperation": submission.requested_operation,
        },
        approval_id=approval_id,
        priority="Normal",
    )
