import pytest

from bari_agentic_lab.workflows.sdlc_assurance import ReleaseCandidate, assess_release


def candidate(**overrides):
    values = {
        "repository": "DJM2050/sample-service",
        "commit_sha": "a" * 40,
        "environment": "production",
        "tests_passed": True,
        "tests_total": 245,
        "critical_findings": 0,
        "high_findings": 0,
        "sbom_present": True,
        "provenance_verified": True,
        "reviewer_approved": True,
        "change_ticket": "CHG-2026-001",
        "artifact_sha256": "b" * 64,
    }
    values.update(overrides)
    return ReleaseCandidate(**values)


def test_wf08_complete_evidence_is_ready_but_never_authorizes_deployment():
    result = assess_release(candidate())
    assert result.status == "ready_for_release_review"
    assert result.blockers == ()
    assert result.deployment_authorized is False


def test_wf08_blocks_failed_tests_security_findings_and_missing_evidence():
    result = assess_release(candidate(
        tests_passed=False,
        critical_findings=1,
        high_findings=2,
        sbom_present=False,
        provenance_verified=False,
        reviewer_approved=False,
    ))
    assert result.status == "blocked"
    assert set(result.blockers) == {
        "tests_failed", "critical_security_findings", "high_security_findings",
        "sbom_missing", "provenance_unverified", "independent_review_missing",
    }


def test_wf08_production_requires_change_ticket():
    result = assess_release(candidate(change_ticket=None))
    assert "production_change_ticket_missing" in result.blockers


def test_wf08_nonproduction_does_not_require_production_change_ticket():
    result = assess_release(candidate(environment="staging", change_ticket=None))
    assert result.status == "ready_for_release_review"


def test_wf08_rejects_malformed_commit_digest_and_boolean_values():
    with pytest.raises(ValueError):
        assess_release(candidate(commit_sha="not-a-sha"))
    with pytest.raises(ValueError):
        assess_release(candidate(artifact_sha256="bad"))
    with pytest.raises(ValueError):
        assess_release(candidate(tests_passed=1))
