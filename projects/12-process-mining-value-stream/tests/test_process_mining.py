from datetime import datetime, timedelta
from ai_native_portfolio.process_mining import EventRecord, analyze


def ev(case, activity, start, hours=1):
    return EventRecord(case, activity, start, start + timedelta(hours=hours))


def test_process_metrics_detect_variants_rework_and_bottleneck():
    t = datetime(2026, 1, 1, 8)
    events = [
        ev("1", "A", t), ev("1", "B", t + timedelta(hours=3)), ev("1", "A", t + timedelta(hours=6)),
        ev("2", "A", t), ev("2", "C", t + timedelta(hours=2)),
    ]
    m = analyze(events, sla_hours=4)
    assert m.cases == 2 and m.variants == 2
    assert m.rework_events == 1
    assert m.sla_breach_rate == 0.5
    assert m.bottleneck_edge is not None


def test_empty_event_log_is_safe():
    m = analyze([], sla_hours=2)
    assert m.cases == 0 and m.bottleneck_edge is None


def test_invalid_timestamp_is_rejected():
    t = datetime(2026, 1, 1, 8)
    bad = EventRecord("1", "A", t, t - timedelta(minutes=1))
    try:
        analyze([bad], 1)
    except ValueError as exc:
        assert "end_ts" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_non_positive_sla_is_rejected():
    try:
        analyze([], 0)
    except ValueError as exc:
        assert "positive" in str(exc)
    else:
        raise AssertionError("expected ValueError")
