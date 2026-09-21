from ai_native_portfolio.code_review_sentinel import review_python, risk_score


def test_detects_eval_and_bare_except():
    src = "def f(x):\n    try:\n        return eval(x)\n    except:\n        return None\n"
    findings = review_python(src)
    rules = {f.rule for f in findings}
    assert {"dynamic-eval", "bare-except"} <= rules
    assert risk_score(findings) >= 16


def test_clean_source_has_no_findings():
    assert review_python("def add(a,b):\n    return a+b\n") == []

def test_detects_unbounded_loop_and_large_function():
    body = "\n".join([f"    x{i} = {i}" for i in range(21)])
    src = f"def big():\n{body}\n    while True:\n        break\n"
    rules = {f.rule for f in review_python(src)}
    assert "large-function" in rules
    assert "unbounded-loop" in rules
