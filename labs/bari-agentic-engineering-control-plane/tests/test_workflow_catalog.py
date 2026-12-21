from importlib.util import find_spec

import pytest

from bari_agentic_lab.workflows.workflow_catalog import (
    get_workflow,
    list_workflows,
    workflow_domains,
)


def test_catalog_contains_thirteen_unique_stable_workflow_ids():
    items = list_workflows()
    assert len(items) == 13
    assert len({item.workflow_id for item in items}) == 13
    assert [item.workflow_id for item in items] == [f"WF-{number:02d}" for number in range(1, 14)]


def test_every_catalog_entry_resolves_to_an_importable_module():
    for item in list_workflows():
        assert find_spec(item.module) is not None


def test_catalog_domains_filter_without_mutating_registry():
    infrastructure = list_workflows("infrastructure")
    assert {item.workflow_id for item in infrastructure} == {"WF-03", "WF-11"}
    assert len(list_workflows()) == 13
    assert "telecom" in workflow_domains()


def test_get_workflow_returns_stable_definition():
    assert get_workflow("WF-12").name == "Identity and access request governance"
    assert get_workflow("WF-13").execution_boundary.startswith("Preflight plus approval-gated A2A dispatch")
    assert get_workflow("WF-10").execution_boundary.startswith("Read-only polling")


def test_unknown_or_invalid_workflow_ids_are_rejected():
    with pytest.raises(ValueError, match="unknown"):
        get_workflow("WF-99")
    with pytest.raises(ValueError, match="string"):
        get_workflow(None)
    with pytest.raises(ValueError, match="non-empty"):
        list_workflows("")
