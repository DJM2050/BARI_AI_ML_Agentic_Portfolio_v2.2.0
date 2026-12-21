"""Discoverable metadata registry for the BARI deterministic workflow packs.

The registry describes workflow entrypoints and safety boundaries. It does
not dynamically execute workflows or grant capabilities.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkflowDefinition:
    workflow_id: str
    name: str
    domain: str
    module: str
    purpose: str
    execution_boundary: str


_WORKFLOWS = (
    WorkflowDefinition("WF-01", "ITSM incident triage", "enterprise_it", "bari_agentic_lab.workflows.incident_triage", "Classify incident priority, resolver group and escalation need.", "Assessment only; does not create or update tickets."),
    WorkflowDefinition("WF-02", "Change governance preflight", "enterprise_it", "bari_agentic_lab.workflows.change_governance", "Assess change risk, evidence and required governance gates.", "Preflight only; does not approve or execute changes."),
    WorkflowDefinition("WF-03", "Infrastructure site readiness", "infrastructure", "bari_agentic_lab.workflows.site_readiness", "Validate site handover gates and evidence completeness.", "Assessment only; site acceptance remains human-owned."),
    WorkflowDefinition("WF-04", "Telecom KPI anomaly triage", "telecom", "bari_agentic_lab.workflows.telecom_anomaly", "Identify abnormal network KPI patterns for NOC investigation.", "Read-only analysis; no network configuration or remediation."),
    WorkflowDefinition("WF-05", "Cybersecurity alert triage", "cybersecurity", "bari_agentic_lab.workflows.security_alert_triage", "Prioritize security alerts and recommend evidence-led escalation.", "Read-only triage; no containment or account changes."),
    WorkflowDefinition("WF-06", "Digital-health data-quality triage", "digital_health", "bari_agentic_lab.workflows.health_data_quality", "Assess operational health-data completeness and quality signals.", "Data-quality assessment only; no diagnosis or clinical decision."),
    WorkflowDefinition("WF-07", "FinOps variance review", "finops", "bari_agentic_lab.workflows.finops_review", "Compare actual and forecast costs against review thresholds.", "Read-only review; no purchase, payment or budget transfer."),
    WorkflowDefinition("WF-08", "SDLC release assurance", "software_delivery", "bari_agentic_lab.workflows.sdlc_assurance", "Validate release evidence, test, security and provenance gates.", "Evidence preflight only; does not authorize deployment."),
    WorkflowDefinition("WF-09", "Enterprise document intake preflight", "enterprise_automation", "bari_agentic_lab.workflows.document_intake", "Validate document metadata, eligibility and evidence digest.", "Metadata-only; no file parsing, OCR, transmission or archive."),
    WorkflowDefinition("WF-10", "UiPath queue lifecycle assessment", "enterprise_automation", "bari_agentic_lab.workflows.uipath_lifecycle", "Classify queue item state after remote identity/reference checks.", "Read-only polling; no retry, Robot mutation or output exposure."),
    WorkflowDefinition("WF-11", "Backup and DR assurance", "infrastructure", "bari_agentic_lab.workflows.backup_dr_assurance", "Compare backup and restore evidence with RPO/RTO and resilience controls.", "Metadata-only; never initiates backup, restore or failover."),
    WorkflowDefinition("WF-12", "Identity and access request governance", "identity_access", "bari_agentic_lab.workflows.access_request_governance", "Check access role policy and independent approval-evidence completeness.", "Ticket-readiness only; identity verification and IAM provisioning remain external."),
    WorkflowDefinition("WF-13", "A2A specialist-agent delegation preflight", "agent_interoperability", "bari_agentic_lab.workflows.a2a_delegation", "Check remote data-sharing classification, task capability scope and evidence requirements.", "Preflight plus approval-gated A2A dispatch; never self-authorizes or accepts remote authorization."),
)


def list_workflows(domain: str | None = None) -> tuple[WorkflowDefinition, ...]:
    """Return the immutable workflow catalogue, optionally filtered by domain."""
    if domain is not None and (not isinstance(domain, str) or not domain.strip()):
        raise ValueError("domain must be a non-empty string when supplied")
    return tuple(item for item in _WORKFLOWS if domain is None or item.domain == domain)


def get_workflow(workflow_id: str) -> WorkflowDefinition:
    """Return one workflow definition by stable ID."""
    if not isinstance(workflow_id, str):
        raise ValueError("workflow_id must be a string")
    for item in _WORKFLOWS:
        if item.workflow_id == workflow_id:
            return item
    raise ValueError("unknown workflow_id")


def workflow_domains() -> tuple[str, ...]:
    """Return sorted unique domain identifiers."""
    return tuple(sorted({item.domain for item in _WORKFLOWS}))
