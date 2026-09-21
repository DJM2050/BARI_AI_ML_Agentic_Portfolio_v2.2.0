import pytest
from ai_native_portfolio.financial_ops_os import FinancialCase, FinancialOperationsOS


def test_low_risk_reconciled_case_recommends_bounded_settlement():
    os = FinancialOperationsOS()
    r = os.recommend(FinancialCase("c1", 100, "ETB", "ET", 0.2, True))
    assert r.action == "settle" and r.requires_human_approval
    assert os.execute(r, False, True).startswith("blocked")
    assert os.execute(r, True, True) == "executed:settle"


def test_unreconciled_case_is_held():
    os = FinancialOperationsOS(); r = os.recommend(FinancialCase("c2", 100, "ETB", "ET", 0.2, False))
    assert r.action == "hold"
    assert os.execute(r, False, False) == "recorded:hold"


def test_invalid_risk_score_rejected():
    with pytest.raises(ValueError, match="risk_score"):
        FinancialOperationsOS().recommend(FinancialCase("c", 1, "ETB", "ET", 1.2, True))


def test_negative_amount_and_high_risk_and_material_authority_gate():
    os = FinancialOperationsOS()
    with pytest.raises(ValueError, match="amount"):
        os.recommend(FinancialCase("n", -1, "ETB", "ET", .2, True))
    high = os.recommend(FinancialCase("h", 10, "ETB", "ET", .8, True))
    assert high.action == "escalate"
    settle = os.recommend(FinancialCase("s", 10, "ETB", "ET", .2, True))
    assert os.execute(settle, True, False) == "blocked:material_authority_required"
