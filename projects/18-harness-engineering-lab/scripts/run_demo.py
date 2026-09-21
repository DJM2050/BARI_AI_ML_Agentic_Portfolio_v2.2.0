from __future__ import annotations
from pathlib import Path
import os, subprocess, sys
root=Path(__file__).resolve().parents[1]
env={**os.environ,"PYTHONPATH":str(root/"src")}
raise SystemExit(subprocess.call([sys.executable,"-m","ai_native_portfolio"],cwd=root,env=env))
