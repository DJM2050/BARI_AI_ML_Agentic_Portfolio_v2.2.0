from decimal import Decimal

import pytest

from bari_agentic_lab.workflows.finops_review import CostLine, assess_finops


def test_wf07_aggregates_costs_and_flags_forecast_overrun():
    result = assess_finops((
        CostLine("NETWORK", "energy", Decimal("100"), Decimal("90"), Decimal("125")),
        CostLine("IT", "cloud", Decimal("200"), Decimal("150"), Decimal("205")),
    ))
    assert result.total_budget == Decimal("300")
    assert result.total_actual == Decimal("240")
    assert result.total_forecast == Decimal("330")
    assert result.portfolio_status == "over_budget"
    assert result.assessments[0].forecast_variance_pct == Decimal("25.00")
    assert result.assessments[0].approval_required is True
    assert "No purchase" in result.action_boundary


def test_wf07_zero_budget_and_zero_forecast_is_safe():
    result = assess_finops((CostLine("OPS", "licensing", 0, 0, 0),))
    assert result.assessments[0].forecast_variance_pct == Decimal("0")
    assert result.portfolio_status == "within_budget"


def test_wf07_zero_budget_with_spend_is_over_budget_without_division_error():
    result = assess_finops((CostLine("OPS", "hosting", 0, 1, 1),))
    assert result.portfolio_status == "over_budget"
    assert result.assessments[0].forecast_variance_pct is None


def test_wf07_flags_near_limit_and_rejects_invalid_inputs():
    result = assess_finops((CostLine("OPS", "cloud", 100, 90, 95),))
    assert result.portfolio_status == "at_risk"
    with pytest.raises(ValueError):
        assess_finops(())
    with pytest.raises(ValueError):
        assess_finops((CostLine("OPS", "cloud", -1, 0, 0),))
    with pytest.raises(ValueError):
        assess_finops((CostLine("OPS", "cloud", 1, 0, 0), CostLine("OPS", "cloud", 1, 0, 0)))



def test_wf07_rejects_non_finite_amounts_and_out_of_range_threshold():
    with pytest.raises(ValueError):
        assess_finops((CostLine("OPS", "cloud", Decimal("NaN"), 0, 0),))
    with pytest.raises(ValueError):
        assess_finops((CostLine("OPS", "cloud", 100, 0, 0),), variance_threshold_pct=Decimal("101"))
