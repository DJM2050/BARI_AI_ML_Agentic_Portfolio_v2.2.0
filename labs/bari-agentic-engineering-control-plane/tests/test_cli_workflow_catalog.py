import json

from bari_agentic_lab.cli import main


def test_cli_lists_all_workflows_without_running_agent(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["bari-agentic-lab", "--list-workflows"])
    main()
    payload = json.loads(capsys.readouterr().out)
    assert len(payload) == 13
    assert payload[0]["workflow_id"] == "WF-01"
    assert payload[-1]["workflow_id"] == "WF-13"


def test_cli_filters_workflows_by_domain(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["bari-agentic-lab", "--workflow-domain", "infrastructure"])
    main()
    payload = json.loads(capsys.readouterr().out)
    assert {item["workflow_id"] for item in payload} == {"WF-03", "WF-11"}


def test_cli_returns_empty_list_for_unknown_domain(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["bari-agentic-lab", "--workflow-domain", "unknown"])
    main()
    assert json.loads(capsys.readouterr().out) == []
