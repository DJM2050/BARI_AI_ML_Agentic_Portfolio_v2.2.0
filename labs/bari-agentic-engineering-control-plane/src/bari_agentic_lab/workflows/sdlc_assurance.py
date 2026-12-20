"""WF-08: AI-native SDLC assurance and release-admission preflight; never deploys."""
from __future__ import annotations

from dataclasses import dataclass
import re


_SHA = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class ReleaseCandidate:
    repository: str
    commit_sha: str
    environment: str
    tests_passed: bool
    tests_total: int
    critical_findings: int
    high_findings: int
    sbom_present: bool
    provenance_verified: bool
    reviewer_approved: bool
    change_ticket: str | None
    artifact_sha256: str


@dataclass(frozen=True)
class ReleaseAssessment:
    repository: str
    commit_sha: str
    status: str
    blockers: tuple[str, ...]
    reviewer_approval_recorded: bool
    deployment_authorized: bool
    artifact_sha256: str
    action_boundary: str


def assess_release(candidate: ReleaseCandidate) -> ReleaseAssessment:
    if not isinstance(candidate.repository, str) or not candidate.repository.strip() or len(candidate.repository) > 200:
        raise ValueError("repository must be a non-empty bounded identifier")
    if not isinstance(candidate.commit_sha, str) or not _SHA.fullmatch(candidate.commit_sha):
        raise ValueError("commit_sha must be a 40-character lowercase Git SHA")
    if candidate.environment not in {"development", "staging", "production"}:
        raise ValueError("environment must be development, staging or production")
    for name in ("tests_passed", "sbom_present", "provenance_verified", "reviewer_approved"):
        if type(getattr(candidate, name)) is not bool:
            raise ValueError(f"{name} must be boolean")
    if type(candidate.tests_total) is not int or candidate.tests_total < 1 or candidate.tests_total > 1_000_000:
        raise ValueError("tests_total must be between 1 and 1000000")
    for name in ("critical_findings", "high_findings"):
        value = getattr(candidate, name)
        if type(value) is not int or value < 0 or value > 1_000_000:
            raise ValueError(f"{name} must be a non-negative bounded integer")
    if not isinstance(candidate.artifact_sha256, str) or not _SHA256.fullmatch(candidate.artifact_sha256):
        raise ValueError("artifact_sha256 must be a 64-character lowercase SHA-256 digest")
    if candidate.change_ticket is not None and (
        not isinstance(candidate.change_ticket, str) or not candidate.change_ticket.strip() or len(candidate.change_ticket) > 100
    ):
        raise ValueError("change_ticket must be null or a non-empty bounded identifier")
    blockers: list[str] = []
    if not candidate.tests_passed:
        blockers.append("tests_failed")
    if candidate.critical_findings:
        blockers.append("critical_security_findings")
    if candidate.high_findings:
        blockers.append("high_security_findings")
    if not candidate.sbom_present:
        blockers.append("sbom_missing")
    if not candidate.provenance_verified:
        blockers.append("provenance_unverified")
    if not candidate.reviewer_approved:
        blockers.append("independent_review_missing")
    if candidate.environment == "production" and candidate.change_ticket is None:
        blockers.append("production_change_ticket_missing")
    status = "blocked" if blockers else "ready_for_release_review"
    return ReleaseAssessment(
        repository=candidate.repository,
        commit_sha=candidate.commit_sha,
        status=status,
        blockers=tuple(blockers),
        reviewer_approval_recorded=candidate.reviewer_approved,
        deployment_authorized=False,
        artifact_sha256=candidate.artifact_sha256,
        action_boundary="Release-admission evidence only. Deployment authorization and production rollout remain separate controls; no deployment was performed.",
    )
