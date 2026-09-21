import pytest
from ai_native_portfolio.finops_router import ModelProfile, RouteRequest, route


def test_routes_cheapest_eligible_model():
    models = [ModelProfile("cheap", .82, 100, .002), ModelProfile("premium", .95, 300, .02)]
    chosen = route(models, RouteRequest(.8, 500, 1000, .1))
    assert chosen.name == "cheap"


def test_refuses_when_constraints_cannot_be_met():
    with pytest.raises(ValueError):
        route([ModelProfile("x", .5, 1000, .5)], RouteRequest(.9, 200, 1000, .01))
