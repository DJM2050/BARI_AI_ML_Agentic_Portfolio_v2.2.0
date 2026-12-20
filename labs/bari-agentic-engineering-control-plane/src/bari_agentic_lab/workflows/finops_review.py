"""WF-07: FinOps variance and investment review; never moves money or places orders."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable


@dataclass(frozen=True)
class CostLine:
    cost_center: str
    category: str
    budget: Decimal
    actual: Decimal
    forecast: Decimal


@dataclass(frozen=True)
class CostCenterAssessment:
    cost_center: str
    budget: Decimal
    actual: Decimal
    forecast: Decimal
    actual_variance: Decimal
    forecast_variance: Decimal
    forecast_variance_pct: Decimal | None
    status: str
    approval_required: bool


@dataclass(frozen=True)
class FinOpsAssessment:
    assessments: tuple[CostCenterAssessment, ...]
    total_budget: Decimal
    total_actual: Decimal
    total_forecast: Decimal
    portfolio_status: str
    human_review_required: bool
    action_boundary: str


def _amount(value: Decimal, field: str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a valid decimal amount") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{field} must be finite and non-negative")
    return amount


def assess_finops(
    lines: Iterable[CostLine],
    *,
    variance_threshold_pct: Decimal = Decimal("10"),
) -> FinOpsAssessment:
    """Assess actual/forecast spend against budget; values are currency-unit agnostic."""
    threshold = _amount(variance_threshold_pct, "variance_threshold_pct")
    if threshold > 1000:
        raise ValueError("variance_threshold_pct must not exceed 1000")
    records = tuple(lines)
    if not records:
        raise ValueError("at least one cost line is required")
    if len(records) > 10000:
        raise ValueError("too many cost lines")
    seen: set[tuple[str, str]] = set()
    totals = {"budget": Decimal("0"), "actual": Decimal("0"), "forecast": Decimal("0")}
    results: list[CostCenterAssessment] = []
    for line in records:
        if not isinstance(line, CostLine):
            raise ValueError("all entries must be CostLine records")
        if not isinstance(line.cost_center, str) or not line.cost_center.strip() or len(line.cost_center) > 80:
            raise ValueError("cost_center must be a non-empty bounded identifier")
        if not isinstance(line.category, str) or not line.category.strip() or len(line.category) > 80:
            raise ValueError("category must be a non-empty bounded identifier")
        key = (line.cost_center, line.category)
        if key in seen:
            raise ValueError("duplicate cost_center/category pair")
        seen.add(key)
        budget = _amount(line.budget, "budget")
        actual = _amount(line.actual, "actual")
        forecast = _amount(line.forecast, "forecast")
        actual_variance = actual - budget
        forecast_variance = forecast - budget
        pct = (forecast_variance / budget * Decimal("100")) if budget else (Decimal("0") if forecast == 0 else None)
        breached = forecast > budget
        near_limit = budget > 0 and forecast >= budget * (Decimal("1") - threshold / Decimal("100"))
        status = "over_budget" if breached else ("at_risk" if near_limit else "within_budget")
        results.append(CostCenterAssessment(
            cost_center=line.cost_center,
            budget=budget,
            actual=actual,
            forecast=forecast,
            actual_variance=actual_variance,
            forecast_variance=forecast_variance,
            forecast_variance_pct=pct,
            status=status,
            approval_required=breached,
        ))
        totals["budget"] += budget
        totals["actual"] += actual
        totals["forecast"] += forecast
    portfolio_status = "over_budget" if any(x.status == "over_budget" for x in results) else (
        "at_risk" if any(x.status == "at_risk" for x in results) else "within_budget"
    )
    return FinOpsAssessment(
        assessments=tuple(results),
        total_budget=totals["budget"],
        total_actual=totals["actual"],
        total_forecast=totals["forecast"],
        portfolio_status=portfolio_status,
        human_review_required=any(x.approval_required or x.status == "at_risk" for x in results),
        action_boundary="Read-only financial review. No purchase, payment, budget transfer or ERP update was performed.",
    )
