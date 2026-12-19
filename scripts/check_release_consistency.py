#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PROJECTS = 34
VERSION_RE = re.compile(r'__version__\\s*=\\s*["\\']([^"\\']+)["\\']')


def read_toml_version(path: Path) -> str:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def read_init_version(path: Path) -> str:
    match = VERSION_RE.search(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"missing __version__ in {path}")
    return match.group(1)


def main() -> int:
    release = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    failures: list[str] = []
    root_pkg = read_toml_version(ROOT / "pyproject.toml")
    root_init = read_init_version(ROOT / "src/ai_native_portfolio/__init__.py")
    if root_pkg != release:
        failures.append(f"root pyproject version {root_pkg!r} != VERSION {release!r}")
    if root_init != release:
        failures.append(f"root __version__ {root_init!r} != VERSION {release!r}")
    projects = sorted((ROOT / "projects").glob("[0-9][0-9]-*"))
    if len(projects) != EXPECTED_PROJECTS:
        failures.append(f"expected {EXPECTED_PROJECTS} project directories, found {len(projects)}")
    for project in projects:
        try:
            version = read_toml_version(project / "pyproject.toml")
        except Exception as exc:
            failures.append(f"{project.name}: invalid pyproject.toml: {exc}")
            continue
        if version != release:
            failures.append(f"{project.name}: pyproject version {version!r} != VERSION {release!r}")
        init_path = project / "src/ai_native_portfolio/__init__.py"
        if init_path.exists():
            try:
                init_version = read_init_version(init_path)
            except ValueError as exc:
                failures.append(f"{project.name}: {exc}")
            else:
                if init_version != release:
                    failures.append(f"{project.name}: __version__ {init_version!r} != VERSION {release!r}")
        config = project / "configs/default.json"
        if config.exists():
            try:
                config_version = str(json.loads(config.read_text(encoding="utf-8"))["release"])
            except Exception as exc:
                failures.append(f"{project.name}: invalid configs/default.json: {exc}")
            else:
                if config_version != release:
                    failures.append(f"{project.name}: config release {config_version!r} != VERSION {release!r}")
    if failures:
        print("RELEASE_CONSISTENCY=FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"RELEASE_CONSISTENCY=PASS version={release} projects={len(projects)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
