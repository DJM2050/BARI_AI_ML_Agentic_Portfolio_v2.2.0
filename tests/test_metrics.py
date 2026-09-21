from ai_native_portfolio.metrics import benchmark, rate


def test_benchmark_and_rate():
    m = benchmark(lambda: 1 + 1, runs=5)
    assert m.runs == 5
    assert m.max_ms >= m.min_ms >= 0
    assert rate([True, False, True]) == 2/3
    assert rate([]) == 0.0
