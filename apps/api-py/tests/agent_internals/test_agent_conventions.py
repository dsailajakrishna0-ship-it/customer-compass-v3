"""The naming and layout rules of agents, nodes and graphs (docs/agents-and-nodes.md, ADR 0048).

Names are PEP 8 with a role suffix, so that while debugging a flow such as "analyst -> analyst" a name tells
which kind of thing it is: agents are `<role>_agent`, nodes `<verb>_node`, graphs `<name>_graph` and runs
`<name>_run`. The `@agent_node` / `@plain_node` marker and the package (`agents/`, `workflow/nodes/`,
`workflow/graphs/`, `workflow/runs/`) say the same thing again.
"""

import importlib
import inspect
import pkgutil
import re
from typing import get_args

import pytest

from app.agent.agents.common import AgentRole
from app.agent.workflow import graphs, runs
from app.agent.workflow.graphs import (
    account_review_graph,
    graph_chat_graph,
    image_chat_graph,
    multi_chat_graph,
    supervised_graph,
)

SNAKE_CASE = re.compile(r"^[a-z][a-z0-9_]*$")
HELPER_FILES = {"__init__", "common", "helpers", "markers", "rules"}  # not nodes, agents or graphs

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
    "graph_chat": {"guard", "retrieve", "expand", "answer"},
    "image_chat": {"guard", "retrieve", "look", "answer"},
}
# The multi-source chat agents call the gateway directly, so their roles are not in `AgentRole`.
CHAT_AGENTS = {"router", "responder", "knowledge", "vision"}


def graph_registries() -> dict[str, dict]:
    found = {
        "account_review": account_review_graph.NODES,
        "approval": account_review_graph.APPROVAL_NODES,
        "supervised": supervised_graph.NODES,
        "multi_chat": multi_chat_graph.NODES,
        "graph_chat": graph_chat_graph.NODES,
        "image_chat": image_chat_graph.NODES,
    }
    try:  # the prebuilt-agent side needs the optional LangChain packages
        from app.frameworks import langchain_agent

        found["frameworks_agent"] = langchain_agent.NODES
    except Exception:  # noqa: BLE001 - optional packages missing
        pass
    return found


def all_node_functions() -> list:
    return [fn for registry in graph_registries().values() for fn in registry.values()]


def modules_in(package_name: str) -> list:
    package = importlib.import_module(package_name)
    return [
        importlib.import_module(f"{package_name}.{info.name}")
        for info in pkgutil.iter_modules(package.__path__)
        if info.name not in HELPER_FILES
    ]


def node_modules() -> list:
    """Every module under `app/agent/workflow/nodes/<graph>/` that is meant to hold one node."""
    modules = []
    for graph in ("account_review", "supervised", "multi_chat", "graph_chat", "image_chat"):
        modules += modules_in(f"app.agent.workflow.nodes.{graph}")
    return modules


def stem(module) -> str:
    return module.__name__.rsplit(".", 1)[-1]


def defined_here(module) -> dict:
    return {
        name: obj
        for name, obj in vars(module).items()
        if getattr(obj, "__module__", None) == module.__name__
        and (inspect.isfunction(obj) or inspect.isclass(obj) or hasattr(obj, "__wrapped__"))
        and not name.startswith("_")
    }


def test_the_persisted_node_names_did_not_change():
    for name, expected in PERSISTED_NAMES.items():
        assert set(graph_registries()[name]) == expected, f"graph {name}: node names are persisted"


@pytest.mark.parametrize("fn", all_node_functions(), ids=lambda fn: fn.__name__)
def test_every_node_is_a_marked_async_node_function(fn):
    assert inspect.iscoroutinefunction(fn), "nodes are async functions"
    assert SNAKE_CASE.match(fn.__name__), "PEP 8: functions are snake_case"
    assert fn.__name__.endswith("_node"), f"{fn.__name__}: node functions end in _node"
    assert getattr(fn, "node_kind", None) in ("plain", "agent"), (
        f"{fn.__name__} needs @plain_node or @agent_node(...)"
    )


@pytest.mark.parametrize("fn", all_node_functions(), ids=lambda fn: fn.__name__)
def test_a_node_lives_in_a_node_file_named_after_it(fn):
    if fn.__module__.startswith("app.frameworks."):
        return  # the optional prebuilt-agent side keeps its node next to its graph
    assert fn.__module__.startswith("app.agent.workflow.nodes."), "nodes live in workflow/nodes/"
    assert stem_of(fn) == fn.__name__, f"{fn.__module__} should be named {fn.__name__}.py"


def stem_of(fn) -> str:
    return fn.__module__.rsplit(".", 1)[-1]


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
        assert stem(module).endswith("_node"), f"{module.__name__}: node files end in _node.py"
        marked = [name for name, obj in defined_here(module).items() if hasattr(obj, "node_kind")]
        assert marked == [stem(module)], f"{module.__name__} should define only {stem(module)}"


def test_no_marked_node_is_left_out_of_a_graph():
    registered = set(all_node_functions())
    for module in node_modules():
        for name, obj in defined_here(module).items():
            if hasattr(obj, "node_kind"):
                assert obj in registered, f"{name} is marked as a node but in no graph"


def test_agent_files_end_in_agent_and_define_a_run_function():
    for module in modules_in("app.agent.agents"):
        assert stem(module).endswith("_agent"), f"{module.__name__}: agent files end in _agent.py"
        names = defined_here(module)
        runner = f"run_{stem(module)}"
        assert runner in names, f"{module.__name__} should define {runner}"
        assert not any(hasattr(obj, "node_kind") for obj in names.values()), (
            "an agent is not a node"
        )


def test_graph_and_run_files_have_their_suffix():
    for module in modules_in("app.agent.workflow.graphs"):
        assert stem(module).endswith("_graph"), f"{module.__name__}: graph files end in _graph.py"
        builders = [
            n for n in defined_here(module) if n.startswith("build_") and n.endswith("_graph")
        ]
        assert builders, f"{module.__name__} should define a build_<name>_graph function"
    for module in modules_in("app.agent.workflow.runs"):
        assert stem(module).endswith("_run"), f"{module.__name__}: run files end in _run.py"
    assert graphs.__name__ and runs.__name__


def test_names_follow_pep8_and_no_name_has_two_kinds():
    kinds = {
        "agent": modules_in("app.agent.agents"),
        "node": node_modules(),
        "graph": modules_in("app.agent.workflow.graphs"),
        "run": modules_in("app.agent.workflow.runs"),
    }
    seen: dict[str, str] = {}
    for kind, modules in kinds.items():
        for module in modules:
            assert SNAKE_CASE.match(stem(module)), f"PEP 8: module {module.__name__} is snake_case"
            for name, obj in defined_here(module).items():
                if inspect.isclass(obj):
                    assert re.match(r"^[A-Z][A-Za-z0-9]*$", name), (
                        f"PEP 8: class {name} is CapWords"
                    )
                elif not name.isupper():
                    assert SNAKE_CASE.match(name), f"PEP 8: function {name} is snake_case"
                if name in seen and seen[name] != kind:
                    pytest.fail(f"{name} is defined as both a {seen[name]} and a {kind}")
                seen[name] = kind
    # a suffix belongs to one kind only
    for name, kind in seen.items():
        for suffix, owner in (("_node", "node"), ("_agent", "agent"), ("_graph", "graph")):
            if name.endswith(suffix):
                assert kind == owner or name.startswith("build_"), (
                    f"{name} ends in {suffix} but is a {kind}"
                )


def test_node_files_do_not_build_graphs():
    # graphs are declared only in workflow/graphs/, never inside a node file
    for module in node_modules():
        source = inspect.getsource(module)
        assert "StateGraph(" not in source and ".compile(" not in source, module.__name__
