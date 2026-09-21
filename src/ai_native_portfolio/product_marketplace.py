from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ProductType(str, Enum):
    API = "API"
    DATA_PRODUCT = "DATA_PRODUCT"
    MODEL = "MODEL"
    AGENT = "AGENT"
    TOOL = "TOOL"
    WORKFLOW = "WORKFLOW"


class Lifecycle(str, Enum):
    DRAFT = "DRAFT"
    REVIEW = "REVIEW"
    PUBLISHED = "PUBLISHED"
    DEPRECATED = "DEPRECATED"
    RETIRED = "RETIRED"


CLASSIFICATION_RANK = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}


@dataclass(slots=True)
class Product:
    product_id: str
    product_type: ProductType
    owner: str
    countries: set[str]
    classification: str = "INTERNAL"
    contract_present: bool = False
    security_evidence: bool = False
    operability_evidence: bool = False
    documentation_present: bool = False
    evaluation_evidence: bool = False
    lifecycle: Lifecycle = Lifecycle.DRAFT
    dependencies: set[str] = field(default_factory=set)
    usage_units: float = 0.0
    successful_units: float = 0.0


@dataclass(slots=True)
class AccessDecision:
    allowed: bool
    reason: str


class ProductMarketplace:
    def __init__(self) -> None:
        self.products: dict[str, Product] = {}

    def register(self, product: Product) -> None:
        if product.classification not in CLASSIFICATION_RANK:
            raise ValueError("unknown classification")
        self.products[product.product_id] = product

    def publish(self, product_id: str) -> None:
        product = self.products[product_id]
        gates = [
            product.contract_present,
            product.security_evidence,
            product.operability_evidence,
            product.documentation_present,
            bool(product.owner),
        ]
        if product.product_type in {ProductType.MODEL, ProductType.AGENT}:
            gates.append(product.evaluation_evidence)
        if not all(gates):
            raise ValueError("publication_gates_not_met")
        missing = [dep for dep in product.dependencies if dep not in self.products or self.products[dep].lifecycle == Lifecycle.RETIRED]
        if missing:
            raise ValueError("dependency_not_resolvable")
        product.lifecycle = Lifecycle.PUBLISHED

    def request_access(self, product_id: str, country: str, consumer_clearance: str) -> AccessDecision:
        product = self.products[product_id]
        if product.lifecycle != Lifecycle.PUBLISHED:
            return AccessDecision(False, "product_not_published")
        if product.countries and country not in product.countries:
            return AccessDecision(False, "country_not_authorized")
        if consumer_clearance not in CLASSIFICATION_RANK:
            return AccessDecision(False, "unknown_clearance")
        if CLASSIFICATION_RANK[consumer_clearance] < CLASSIFICATION_RANK[product.classification]:
            return AccessDecision(False, "classification_not_authorized")
        return AccessDecision(True, "access_granted")

    def meter(self, product_id: str, units: float, successful_units: float) -> None:
        if units < 0 or successful_units < 0 or successful_units > units:
            raise ValueError("invalid_usage")
        product = self.products[product_id]
        product.usage_units += units
        product.successful_units += successful_units

    def impact_of_retirement(self, product_id: str) -> list[str]:
        return sorted(p.product_id for p in self.products.values() if product_id in p.dependencies)
