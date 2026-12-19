#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PROJECTS = 34
REQUIRED = (
    "README.md", "pyproject.toml", "project.yaml", "Makefile", "Dockerfile",
    "SECURITY.md", "CONTRIBUTING.md", "src/ai_native_portfolio/__init__.py",
    "tests", "examples", "configs", "docs/ARCHITECTURE.md", "docs/EVALUATION.md",
    "docs/EVIDENCE.md", "docs/THREAT_MODEL.md", "docs/RUNBOOK.md",
    ".github/workflows/ci.yml",
)


def main() -> int:
    projects = sorted((ROOT / "projects").glob("[0-9][0-9]-*"))
    failures: list[str] = []
    if len(projects) != EXPECTED_PROJECTS:
        failures.append(f"expected {EXPECTED_PROJECTS} project directories, found {len(projects)}")
    names = [p.name for p in projects]
    for i in range(1, EXPECTED_PROJECTS + 1):
        prefix = f"{i:02d}-"
        if not any(name.startswith(prefix) for name in names):
            failures.append(f"missing project prefix {prefix}")
    for project in projects:
        for rel in REQUIRED:
            if not (project / rel).exists():
                failures.append(f"{project.name}: missing {rel}")
        src_files = list((project / "src").rglob("*.py")) if (project / "src").exists() else []
        tests = list((project / "tests").glob("test_*.py")) if (project / "tests").exists() else []
        if not src_files:
            failures.append(f"{project.name}: no Python source files")
        if not tests:
            failures.append(f"{project.name}: no test_*.py files")
    if failures:
        print("PROJECT_LAYOUT=FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"PROJECT_LAYOUT=PASS projects={len(projects)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
