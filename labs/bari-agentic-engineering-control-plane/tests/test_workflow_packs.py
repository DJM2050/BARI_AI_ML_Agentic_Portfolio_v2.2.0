import pytest

from bari_agentic_lab.workflows.incident_triage import Incident, triage_incident
from bari_agentic_lab.workflows.site_readiness import (
    REQUIRED_SITE_GATES,
    SiteReadiness,
    assess_site_readiness,
)
from bari_agentic_lab.workflows.telecom_anomaly import TelecomKPI, investigate_kpi


def test_wf01_incident_triage_routes_and_escalates_high_priority():
    result = triage_incident(Incident("INC-001", "core_network", "Core service unavailable", 4, 4, ("SITE-01",)))
    assert result.priority == "P1"
    assert result.resolver_group == "Network Operations"
    assert result.status == "requires_human_review"
    assert result.escalation_required is True
    assert "No ticket was created" in result.rationale[-1]


def test_wf01_unknown_service_falls_back_and_low_priority_is_not_escalated():
    result = triage_incident(Incident("INC-002", "unknown_service", "Minor issue", 1, 1))
    assert result.priority == "P4"
    assert result.resolver_group == "Service Desk"
    assert result.status == "ready_for_itsm_submission"


def test_wf01_rejects_invalid_priority_inputs():
    with pytest.raises(ValueError):
        triage_incident(Incident("INC-003", "core_network", "Bad impact", 5, 2))
    with pytest.raises(ValueError):
        triage_incident(Incident("INC-004", "core_network", "", 2, 2))


def test_wf03_site_readiness_blocks_missing_evidence_and_requires_acceptance():
    result = assess_site_readiness(SiteReadiness("SITE-100", ("power", "grounding"), ("evidence://power",)))
    assert result.status == "blocked_missing_evidence"
    assert "transmission" in result.missing_gates
    assert result.human_acceptance_required is True


def test_wf03_complete_gate_set_is_ready_for_human_acceptance_not_auto_accepted():
    result = assess_site_readiness(SiteReadiness("SITE-101", REQUIRED_SITE_GATES, ("evidence://handover",)))
    assert result.status == "ready_for_human_acceptance"
    assert result.missing_gates == ()
    assert result.human_acceptance_required is True


def test_wf03_rejects_unknown_and_duplicate_gates():
    with pytest.raises(ValueError):
        assess_site_readiness(SiteReadiness("SITE-102", ("power", "unknown")))
    with pytest.raises(ValueError):
        assess_site_readiness(SiteReadiness("SITE-103", ("power", "power")))


def test_wf04_telecom_kpi_anomaly_is_read_only_and_escalates():
    result = investigate_kpi(TelecomKPI("SITE-200", 88.0, 6.0, 5.0, 620.0))
    assert result.severity == "critical"
    assert result.status == "requires_noc_investigation"
    assert len(result.signals) == 4
    assert "no network configuration" in result.action_boundary


def test_wf04_normal_kpi_has_no_anomaly_and_invalid_values_rejected():
    normal = investigate_kpi(TelecomKPI("SITE-201", 99.0, 0.5, 80.0, 200.0))
    assert normal.status == "no_anomaly_detected"
    assert normal.severity == "normal"
    with pytest.raises(ValueError):
        investigate_kpi(TelecomKPI("SITE-202", 101.0, 0.5, 80.0, 200.0))
