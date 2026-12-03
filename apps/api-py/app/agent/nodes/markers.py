"""Markers that say what kind of node a function is.

A LangGraph node is any function registered with `graph.add_node(name, fn)`; nothing about the function
says so. These two decorators put the answer on the function itself, so a reader (and the convention test)
can tell, without opening the graph file:

- `@plain_node`: plain code: guards, CRM and tool calls, scans, writes. No model call that decides.
- `@agent_node("analyst")`: runs one or more agents (`app/agent/agents/`): a model call with a
  role, a system prompt and a reply parser.

They only set attributes (`node_kind`, `node_agents`) and return the same function, so a marked function
behaves exactly as before.
"""

from collections.abc import Callable
from typing import Any


def plain_node[F: Callable[..., Any]](fn: F) -> F:
    fn.node_kind = "plain"  # type: ignore[attr-defined]
    fn.node_agents = ()  # type: ignore[attr-defined]
    return fn


def agent_node(*agents: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Marks a node that runs the named agents (their role names, e.g. "analyst")."""
    if not agents:
        raise ValueError("agent_node needs the name of at least one agent")

    def mark[F: Callable[..., Any]](fn: F) -> F:
        fn.node_kind = "agent"  # type: ignore[attr-defined]
        fn.node_agents = tuple(agents)  # type: ignore[attr-defined]
        return fn

    return mark
