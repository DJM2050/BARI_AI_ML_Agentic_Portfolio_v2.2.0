import pytest
from ai_native_portfolio.product_marketplace import Product, ProductMarketplace, ProductType


def ready(product_id="api.recon.v1", product_type=ProductType.API, classification="INTERNAL", deps=None):
    return Product(product_id, product_type, "owner", {"ET"}, classification, True, True, True, True, product_type in {ProductType.MODEL, ProductType.AGENT}, dependencies=set(deps or []))


def test_publication_and_access_are_separate_controls():
    m = ProductMarketplace(); p = ready(classification="RESTRICTED"); m.register(p); m.publish(p.product_id)
    assert not m.request_access(p.product_id, "ET", "INTERNAL").allowed
    assert m.request_access(p.product_id, "ET", "RESTRICTED").allowed


def test_agent_requires_evaluation_evidence():
    m = ProductMarketplace(); p = ready("agent.recon.v1", ProductType.AGENT); p.evaluation_evidence = False; m.register(p)
    with pytest.raises(ValueError, match="publication_gates"):
        m.publish(p.product_id)


def test_dependency_impact_and_metering():
    m = ProductMarketplace(); api = ready(); agent = ready("agent.recon.v1", ProductType.AGENT, deps={api.product_id})
    m.register(api); m.publish(api.product_id); m.register(agent); m.publish(agent.product_id)
    assert m.impact_of_retirement(api.product_id) == [agent.product_id]
    m.meter(agent.product_id, 100, 99)
    assert agent.successful_units == 99


def test_invalid_classification_dependency_access_and_usage_paths():
    m = ProductMarketplace()
    bad = ready(); bad.classification = "SECRET"
    with pytest.raises(ValueError, match="classification"):
        m.register(bad)
    dep = ready("agent.dep", ProductType.AGENT, deps={"missing"}); m.register(dep)
    with pytest.raises(ValueError, match="dependency"):
        m.publish(dep.product_id)
    draft = ready("api.draft"); m.register(draft)
    assert m.request_access(draft.product_id, "ET", "INTERNAL").reason == "product_not_published"
    p = ready("api.country"); m.register(p); m.publish(p.product_id)
    assert m.request_access(p.product_id, "KE", "INTERNAL").reason == "country_not_authorized"
    assert m.request_access(p.product_id, "ET", "UNKNOWN").reason == "unknown_clearance"
    with pytest.raises(ValueError, match="invalid_usage"):
        m.meter(p.product_id, 1, 2)
