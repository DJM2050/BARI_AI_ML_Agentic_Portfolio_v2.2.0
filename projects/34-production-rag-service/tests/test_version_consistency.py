from ai_native_portfolio import __version__
from ai_native_portfolio.integrations.config import ProductionSettings
from ai_native_portfolio.integrations.service_factory import create_app


def test_fastapi_reports_project_package_version():
    assert __version__ == "2.2.0"
    app = create_app(rag_service=object(), settings=ProductionSettings())
    assert app.version == __version__
