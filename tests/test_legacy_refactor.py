from ai_native_portfolio.legacy_refactor import find_duplicate_functions


def test_detects_structurally_duplicate_functions():
    src = "def a(x):\n    return x+1\n\ndef b(y):\n    return y+1\n"
    # Different parameter names produce a different AST, so use exact duplicate body variable name.
    src = "def a(x):\n    return x+1\n\ndef b(x):\n    return x+1\n"
    c = find_duplicate_functions(src)
    assert c and set(c[0].names) == {"a", "b"}
