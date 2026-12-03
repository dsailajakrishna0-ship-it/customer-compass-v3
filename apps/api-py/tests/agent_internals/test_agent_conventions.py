"""The naming and layout rules of agents, nodes and graphs (docs/agents-and-nodes.md, ADR 0040).

Names follow PEP 8. What a thing IS comes from where it lives (`agents/`, `nodes/`, `graphs/`), from the
`@agent_node` / `@plain_node` marker and from these tests, not from a name suffix.
"""

import importlib
import inspect
import pkgutil
import re
from typing import get_args

import pytest

from app.agent import agents
from app.agent.agents.common import AgentRole
from app.agent.graphs import account_review, multi_chat, supervised

SNAKE_CASE = re.compile(r"^[a-z][a-z0-9_]*$")
NOT_NODES = {"__init__", "common", "helpers", "markers", "rules"}

# The graph node NAMES are stored in the Postgres checkpoints of paused runs and appear in traces, API
# responses and tests. Renaming one breaks resuming a saved run, so they are pinned here. Add a name only
# when a node is added; never edit an existing one.
PERSISTED_NAMES = {
    "account_review": {
        "classify",
        "evidence",
        "documents",
        "analyze",
        "review",
        "prepare_revision",
        "draft",
    },
    "approval": {"human_approval", "write"},
    "supervised": {
        "supervisor",
        "crm_facts",
        "researcher",
        "analyst",
        "reviewer",
        "drafter",
        "answerer",
    },
    "multi_chat": {
        "guard",
        "router",
        "plan_all",
        "search",
        "respond",
        "agent_turn",
        "run_tools",
        "force_final",
        "finish",
    },
}
# The multi-source chat agents call the gateway directly, so their roles are not in `AgentRole`.
CHAT_AGENTS = {"router", "responder", "knowledge"}


def graphs() -> dict[str, dict]:
    found = {
        "account_review": account_review.NODES,
        "approval": account_review.APPROVAL_NODES,
        "supervised": supervised.NODES,
        "multi_chat": multi_chat.NODES,
    }
    try:  # the prebuilt-agent side needs the optional LangChain packages
        from app.frameworks import langchain_agent

        found["frameworks_agent"] = langchain_agent.NODES
    except Exception:  # noqa: BLE001 - optional packages missing
        pass
    return found


def all_node_functions() -> list:
    return [fn for registry in graphs().values() for fn in registry.values()]


def node_modules() -> list:
    """Every module under `app/agent/nodes/<graph>/` that is meant to hold one node."""
    modules = []
    for package in ("account_review", "supervised", "multi_chat"):
        pkg = importlib.import_module(f"app.agent.nodes.{package}")
        for info in pkgutil.iter_modules(pkg.__path__):
            if info.name not in NOT_NODES:
                modules.append(importlib.import_module(f"{pkg.__name__}.{info.name}"))
    return modules


def test_the_persisted_node_names_did_not_change():
    for name, expected in PERSISTED_NAMES.items():
        assert set(graphs()[name]) == expected, f"graph {name}: node names are persisted"


@pytest.mark.parametrize("fn", all_node_functions(), ids=lambda fn: fn.__name__)
def test_every_node_is_a_marked_async_snake_case_function(fn):
    assert inspect.iscoroutinefunction(fn), "nodes are async functions"
    assert SNAKE_CASE.match(fn.__name__), "PEP 8: functions are snake_case"
    assert getattr(fn, "node_kind", None) in ("plain", "agent"), (
        f"{fn.__name__} needs @plain_node or @agent_node(...)"
    )


@pytest.mark.parametrize("fn", all_node_functions(), ids=lambda fn: fn.__name__)
def test_a_node_lives_in_a_file_named_after_it(fn):
    stem = fn.__module__.rsplit(".", 1)[-1]
    if fn.__module__.startswith("app.frameworks."):
        return  # the optional prebuilt-agent side keeps its node next to its graph
    assert fn.__module__.startswith("app.agent.nodes."), "nodes live under app/agent/nodes/"
    assert stem == fn.__name__, f"{fn.__module__} should be named {fn.__name__}.py"


@pytest.mark.parametrize("fn", all_node_functions(), ids=lambda fn: fn.__name__)
def test_the_agents_a_node_runs_are_real_agents(fn):
    names = fn.node_agents
    if fn.node_kind == "plain":
        assert names == ()
        return
    assert names, "an agent node names the agents it runs"
    allowed = set(get_args(AgentRole)) | CHAT_AGENTS
    assert set(names) <= allowed, f"unknown agent in {fn.__name__}: {names}"


def test_each_node_file_holds_exactly_one_node():
    for module in node_modules():
        marked = [
            name
            for name, obj in vars(module).items()
            if callable(obj)
            and getattr(obj, "__module__", None) == module.__name__
            and hasattr(obj, "node_kind")
        ]
        stem = module.__name__.rsplit(".", 1)[-1]
        assert marked == [stem], f"{module.__name__} should define only the node {stem}"


def test_no_marked_node_is_left_out_of_a_graph():
    registered = set(all_node_functions())
    for module in node_modules():
        for obj in vars(module).values():
            if getattr(obj, "__module__", None) == module.__name__ and hasattr(obj, "node_kind"):
                assert obj in registered, f"{obj.__name__} is marked as a node but in no graph"


def public_names(module) -> set[str]:
    return {
        name
        for name, obj in vars(module).items()
        if not name.startswith("_")
        and getattr(obj, "__module__", None) == module.__name__
        and (inspect.isfunction(obj) or inspect.isclass(obj))
    }


def modules_in(package) -> list:
    return [
        importlib.import_module(f"{package.__name__}.{info.name}")
        for info in pkgutil.iter_modules(package.__path__)
        if info.name != "__init__"
    ]


def test_names_follow_pep8_and_do_not_collide_across_agents_and_nodes():
    agent_modules = modules_in(agents)
    node_names = {fn.__name__ for fn in all_node_functions()}
    node_stems = {m.__name__.rsplit(".", 1)[-1] for m in node_modules()}
    agent_names: set[str] = set()
    for module in agent_modules:
        stem = module.__name__.rsplit(".", 1)[-1]
        assert SNAKE_CASE.match(stem), f"PEP 8: module {module.__name__} must be snake_case"
        agent_names |= public_names(module)
    for module in agent_modules + node_modules():
        for name, obj in vars(module).items():
            if getattr(obj, "__module__", None) != module.__name__ or name.startswith("_"):
                continue
            if inspect.isclass(obj):
                assert re.match(r"^[A-Z][A-Za-z0-9]*$", name), f"PEP 8: class {name} is CapWords"
            elif inspect.isfunction(obj):
                assert SNAKE_CASE.match(name), f"PEP 8: function {name} is snake_case"
    agent_stems = {m.__name__.rsplit(".", 1)[-1] for m in agent_modules} - {"common"}
    assert not agent_names & node_names, (
        f"same name in agents and nodes: {agent_names & node_names}"
    )
    assert not agent_stems & node_stems, (
        f"same file name in agents and nodes: {agent_stems & node_stems}"
    )


def test_the_nodes_package_has_no_graph_building_code():
    # graphs are declared in app/agent/graphs/, never inside a node file
    for module in node_modules():
        source = inspect.getsource(module)
        assert "StateGraph(" not in source and ".compile(" not in source, module.__name__
