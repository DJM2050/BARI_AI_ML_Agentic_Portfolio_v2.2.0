from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class FinancialCase:
    case_id: str
    amount: float
    currency: str
    country: str
    risk_score: float
    reconciled: bool


@dataclass(slots=True)
class FinancialRecommendation:
    action: str
    reason: str
    side_effect: str
    requires_human_approval: bool


class FinancialOperationsOS:
    """Synthetic BARI reference for bounded AI recommendations around financial operations."""

    def recommend(self, case: FinancialCase) -> FinancialRecommendation:
        if case.amount < 0:
            raise ValueError("amount cannot be negative")
        if not 0 <= case.risk_score <= 1:
            raise ValueError("risk_score must be between 0 and 1")
        if not case.reconciled:
            return FinancialRecommendation("hold", "reconciliation_incomplete", "none", True)
        if case.risk_score >= 0.7:
            return FinancialRecommendation("escalate", "risk_threshold_exceeded", "case_metadata", True)
        return FinancialRecommendation("settle", "controls_satisfied", "material_financial", True)

    def execute(self, recommendation: FinancialRecommendation, human_approved: bool, material_authority: bool) -> str:
        if recommendation.side_effect == "material_financial":
            if not human_approved:
                return "blocked:human_approval_required"
            if not material_authority:
                return "blocked:material_authority_required"
        if recommendation.action in {"hold", "escalate"}:
            return f"recorded:{recommendation.action}"
        return f"executed:{recommendation.action}"
