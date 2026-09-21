from ai_native_portfolio.sovereign_factory import CountryCell, DeploymentRequest, SovereignDeploymentFactory


def factory():
    f = SovereignDeploymentFactory("1.0")
    f.register_cell(CountryCell("ET", "ET", {"private-et", "approved-cloud"}, {"oidc", "audit"}, {"local-payments"}))
    return f


def test_valid_country_cell_deployment():
    d = factory().validate(DeploymentRequest("ET", "ET", "private-et", {"oidc", "audit"}, "local-payments"))
    assert d.allowed


def test_residency_violation_is_blocked():
    d = factory().validate(DeploymentRequest("ET", "EU", "private-et", {"oidc", "audit"}, "local-payments"))
    assert d.reason == "data_residency_violation"


def test_missing_control_is_blocked():
    d = factory().validate(DeploymentRequest("ET", "ET", "private-et", {"oidc"}, "local-payments"))
    assert d.reason == "required_controls_missing"


def test_unknown_country_model_and_adapter_are_blocked():
    f = factory()
    assert f.validate(DeploymentRequest("KE", "KE", "x", set())).reason == "country_cell_not_registered"
    assert f.validate(DeploymentRequest("ET", "ET", "unapproved", {"oidc", "audit"}, "local-payments")).reason == "model_route_not_approved"
    assert f.validate(DeploymentRequest("ET", "ET", "private-et", {"oidc", "audit"}, "missing")).reason == "country_adapter_missing"
