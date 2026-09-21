from __future__ import annotations
import importlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
module = importlib.import_module("ai_native_portfolio.workforce_control_tower")
public = sorted(n for n in dir(module) if not n.startswith("_"))
print({"project": "13-digital-workforce-control-tower", "module": module.__name__, "public_api": public[:25]})
