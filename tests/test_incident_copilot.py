from ai_native_portfolio.incident_copilot import Evidence, investigate


def test_recent_deploy_regression_ranked_first():
    items = [Evidence("deploy","deploy","recent"), Evidence("logs","errors","spike"), Evidence("db","db_latency","high")]
    hypotheses = investigate(items)
    assert hypotheses[0].cause == "recent deployment regression"

def test_db_and_cpu_hypotheses_are_supported():
    items = [
        Evidence("db","db_latency","high"), Evidence("api","api_latency","high"),
        Evidence("host","cpu","high"), Evidence("lb","traffic","normal")
    ]
    causes = {h.cause for h in investigate(items)}
    assert "database latency is propagating to API" in causes
    assert "compute regression or runaway worker" in causes
