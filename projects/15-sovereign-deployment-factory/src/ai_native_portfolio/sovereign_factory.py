from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class CountryCell:
    country: str
    data_residency: str
    allowed_model_routes: set[str]
    required_controls: set[str]
    adapters: set[str] = field(default_factory=set)


@dataclass(slots=True)
class DeploymentRequest:
    country: str
    data_location: str
    model_route: str
    controls: set[str]
    required_adapter: str | None = None


@dataclass(slots=True)
class DeploymentDecision:
    allowed: bool
    reason: str
    pattern: str = "common-core + sovereign-country-cell"


class SovereignDeploymentFactory:
    """Standardize the platform; localize regulatory and jurisdiction obligations."""

    def __init__(self, common_core_version: str) -> None:
        self.common_core_version = common_core_version
        self.cells: dict[str, CountryCell] = {}

    def register_cell(self, cell: CountryCell) -> None:
        self.cells[cell.country] = cell

    def validate(self, request: DeploymentRequest) -> DeploymentDecision:
        cell = self.cells.get(request.country)
        if cell is None:
            return DeploymentDecision(False, "country_cell_not_registered")
        if request.data_location != cell.data_residency:
            return DeploymentDecision(False, "data_residency_violation")
        if request.model_route not in cell.allowed_model_routes:
            return DeploymentDecision(False, "model_route_not_approved")
        if not cell.required_controls.issubset(request.controls):
            return DeploymentDecision(False, "required_controls_missing")
        if request.required_adapter and request.required_adapter not in cell.adapters:
            return DeploymentDecision(False, "country_adapter_missing")
        return DeploymentDecision(True, "deployment_policy_satisfied")
