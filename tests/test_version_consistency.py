from pathlib import Path
import tomllib

from ai_native_portfolio import __version__
from ai_native_portfolio.integrations.config import ProductionSettings
from ai_native_portfolio.integrations.service_factory import create_app


def test_release_version_matches_package_metadata_and_version_file():
    root = Path(__file__).resolve().parents[1]
    metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert __version__ == metadata["project"]["version"] == (root / "VERSION").read_text().strip()
    assert __version__ == "2.2.0"


def test_fastapi_reports_package_version():
    app = create_app(rag_service=object(), settings=ProductionSettings())
    assert app.version == __version__
