from __future__ import annotations

import ast
from collections import defaultdict
from dataclasses import dataclass


@dataclass(slots=True)
class RefactorCandidate:
    kind: str
    names: list[str]
    reason: str


def find_duplicate_functions(source: str) -> list[RefactorCandidate]:
    tree = ast.parse(source)
    bodies: dict[str, list[str]] = defaultdict(list)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            normalized = ast.dump(ast.Module(body=node.body, type_ignores=[]), include_attributes=False)
            bodies[normalized].append(node.name)
    return [
        RefactorCandidate("duplicate-function", names, "Functions have structurally identical implementations")
        for names in bodies.values() if len(names) > 1
    ]
