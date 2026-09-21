from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(slots=True)
class Finding:
    rule: str
    severity: str
    line: int
    message: str


def review_python(source: str) -> list[Finding]:
    tree = ast.parse(source)
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(Finding("bare-except", "high", node.lineno, "Bare except can hide operational failures."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "eval":
            findings.append(Finding("dynamic-eval", "critical", node.lineno, "eval() is unsafe for untrusted input."))
        if isinstance(node, ast.FunctionDef) and len(node.body) > 20:
            findings.append(Finding("large-function", "medium", node.lineno, "Function is large enough to increase review cost."))
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            findings.append(Finding("unbounded-loop", "high", node.lineno, "Unbounded retry/loop requires a termination policy."))
    return findings


def risk_score(findings: list[Finding]) -> int:
    weights = {"low": 1, "medium": 3, "high": 6, "critical": 10}
    return sum(weights[f.severity] for f in findings)
