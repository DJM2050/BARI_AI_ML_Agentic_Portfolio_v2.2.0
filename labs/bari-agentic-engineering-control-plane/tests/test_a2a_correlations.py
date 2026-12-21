import pytest

from bari_agentic_lab.adapters.a2a_correlations import (
    SQLiteTaskCorrelationStore,
    TaskCorrelationConflict,
)


def test_correlation_store_persists_remote_to_bari_binding(tmp_path):
    path = str(tmp_path / "correlations.sqlite3")
    first = SQLiteTaskCorrelationStore(path)
    first.bind("remote-1", "bari-1", "https://agent.example.com")
    second = SQLiteTaskCorrelationStore(path)
    assert second.resolve("remote-1", "https://agent.example.com") == "bari-1"


def test_correlation_store_is_idempotent_for_same_binding(tmp_path):
    store = SQLiteTaskCorrelationStore(str(tmp_path / "correlations.sqlite3"))
    store.bind("remote-1", "bari-1", "https://agent.example.com")
    store.bind("remote-1", "bari-1", "https://agent.example.com/")
    assert store.resolve("remote-1", "https://agent.example.com") == "bari-1"


def test_correlation_store_rejects_cross_task_rebinding(tmp_path):
    store = SQLiteTaskCorrelationStore(str(tmp_path / "correlations.sqlite3"))
    store.bind("remote-1", "bari-1", "https://agent.example.com")
    with pytest.raises(TaskCorrelationConflict):
        store.bind("remote-1", "bari-2", "https://agent.example.com")


def test_correlation_store_isolated_by_agent_origin(tmp_path):
    store = SQLiteTaskCorrelationStore(str(tmp_path / "correlations.sqlite3"))
    store.bind("remote-1", "bari-1", "https://agent-a.example.com")
    assert store.resolve("remote-1", "https://agent-b.example.com") is None


def test_correlation_store_rejects_non_https_origin(tmp_path):
    store = SQLiteTaskCorrelationStore(str(tmp_path / "correlations.sqlite3"))
    with pytest.raises(ValueError, match="HTTPS"):
        store.bind("remote-1", "bari-1", "http://agent.example.com")
