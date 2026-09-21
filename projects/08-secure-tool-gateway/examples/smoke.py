from __future__ import annotations
import importlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
module = importlib.import_module("ai_native_portfolio.secure_tool_gateway")
public = sorted(n for n in dir(module) if not n.startswith("_"))
print({"project": "08-secure-tool-gateway", "module": module.__name__, "public_api": public[:25]})
