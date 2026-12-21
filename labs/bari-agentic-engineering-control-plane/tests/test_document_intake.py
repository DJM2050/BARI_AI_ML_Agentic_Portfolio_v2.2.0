import pytest

from bari_agentic_lab.workflows.document_intake import DocumentSubmission, assess_document


def submission(**overrides):
    values = {
        "document_id": "DOC-001",
        "filename": "invoice.pdf",
        "media_type": "application/pdf",
        "size_bytes": 1024,
        "sha256": "a" * 64,
        "source_system": "finance-portal",
        "sensitivity": "internal",
        "contains_personal_data": False,
        "requested_operation": "extract",
    }
    values.update(overrides)
    return DocumentSubmission(**values)


def test_wf09_internal_document_is_candidate_only_after_separate_approval():
    result = assess_document(submission())
    assert result.status == "ready_for_approval"
    assert result.approval_required is True
    assert result.uipath_queue_candidate is True
    assert result.content_inspected is False
    assert "No document content was opened" in result.action_boundary


@pytest.mark.parametrize(
    ("overrides", "blocker"),
    [
        ({"sensitivity": "restricted"}, "restricted_data_requires_privacy_officer_review"),
        ({"contains_personal_data": True}, "personal_data_requires_privacy_review"),
        ({"sensitivity": "confidential"}, "confidential_data_requires_data_owner_review"),
    ],
)
def test_wf09_sensitive_documents_are_blocked(overrides, blocker):
    result = assess_document(submission(**overrides))
    assert result.status == "blocked_pending_review"
    assert blocker in result.blockers
    assert result.uipath_queue_candidate is False
    assert result.approval_required is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"filename": "../secret.pdf"},
        {"filename": "folder\\secret.pdf"},
        {"media_type": "application/x-msdownload"},
        {"size_bytes": 0},
        {"size_bytes": 25_000_001},
        {"sha256": "not-a-digest"},
        {"requested_operation": "execute"},
        {"contains_personal_data": 1},
    ],
)
def test_wf09_rejects_invalid_metadata(overrides):
    with pytest.raises(ValueError):
        assess_document(submission(**overrides))


def test_wf09_rejects_non_submission_objects():
    with pytest.raises(ValueError, match="DocumentSubmission"):
        assess_document({"document_id": "DOC-001"})
