from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
paths = [ROOT / "docker-compose.integration.yml", *sorted((ROOT / "k8s").rglob("*.yaml")), *sorted((ROOT / "observability").glob("*.yml")), *sorted((ROOT / "observability").glob("*.yaml"))]
errors = []
for path in paths:
    try:
        docs = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
        if not docs or all(doc is None for doc in docs):
            errors.append(f"{path.relative_to(ROOT)}: empty YAML")
    except Exception as exc:
        errors.append(f"{path.relative_to(ROOT)}: {exc}")
if errors:
    print("YAML_VALIDATION=FAIL")
    print("\n".join(errors))
    raise SystemExit(1)
print(f"YAML_VALIDATION=PASS files={len(paths)}")
