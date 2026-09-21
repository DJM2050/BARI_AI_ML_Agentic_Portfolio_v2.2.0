from __future__ import annotations
import importlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
module = importlib.import_module("ai_native_portfolio.long_horizon_agent")
public = sorted(n for n in dir(module) if not n.startswith("_"))
print({"project": "27-long-horizon-agents", "module": module.__name__, "public_api": public[:25]})
