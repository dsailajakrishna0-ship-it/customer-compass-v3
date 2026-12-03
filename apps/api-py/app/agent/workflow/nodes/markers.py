"""Markers that say what kind of node a function is, and make every node run identifiable in logs and spans.

A LangGraph node is any function registered with `graph.add_node(name, fn)`; nothing about the function
says so. These two decorators put the answer on the function itself, so a reader (and the convention test)
can tell, without opening the graph file:

- `@plain_node`: plain code: guards, CRM and tool calls, scans, writes. No model call that decides.
- `@agent_node("analyst")`: runs one or more agents (`app/agent/agents/*_agent.py`): a model call with a
  role, a system prompt and a reply parser.

The marked function behaves as before (same arguments, same result, same exceptions). Two things are added,
and only to logs and spans, never to API responses:

- the attributes `node_kind`, `node_agents` on the function (for the convention test);
- while the node runs, `current_node` (runtime/node_info.py) is set, so the step spans of that node carry
  `agent.node.function`, `agent.node.kind`, `agent.node.agent_role` and `agent.node.graph_name`, and one log
  line is written per node run:

    node_run node_function=analyze_node node_kind=agent agent_role=analyst graph_node=analyze status=ok duration_ms=412
"""

import functools
import logging
import time
from collections.abc import Callable
from typing import Any

from langgraph.config import get_config
from langgraph.errors import GraphInterrupt

from app.agent.runtime.node_info import NodeInfo, current_node

logger = logging.getLogger("app.agent.node")


def _graph_node_name() -> str | None:
    """The name string the graph registered this node under (LangGraph puts it in the run's metadata)."""
    try:
        return get_config().get("metadata", {}).get("langgraph_node")
    except Exception:  # noqa: BLE001 - called outside a graph run (a node called directly)
        return None


def _instrument(fn: Callable[..., Any], kind: str, agents: tuple[str, ...]) -> Callable[..., Any]:
    @functools.wraps(fn)
    async def run(*args: Any, **kwargs: Any) -> Any:
        info = NodeInfo(fn.__name__, kind, agents, _graph_node_name())
        token = current_node.set(info)
        started = time.monotonic()
        status = "ok"
        try:
            return await fn(*args, **kwargs)
        except GraphInterrupt:
            status = "paused"  # the approval gate: not an error
            raise
        except BaseException:
            status = "error"
            raise
        finally:
            current_node.reset(token)
            logger.info(
                "node_run node_function=%s node_kind=%s agent_role=%s graph_node=%s status=%s duration_ms=%d",
                info.function,
                info.kind,
                ",".join(info.agent_roles) or "-",
                info.graph_node or "-",
                status,
                int((time.monotonic() - started) * 1000),
            )

    run.node_kind = kind  # type: ignore[attr-defined]
    run.node_agents = agents  # type: ignore[attr-defined]
    return run


def plain_node[F: Callable[..., Any]](fn: F) -> F:
    return _instrument(fn, "plain", ())  # type: ignore[return-value]


def agent_node(*agents: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Marks a node that runs the named agents (their role names, e.g. "analyst")."""
    if not agents:
        raise ValueError("agent_node needs the name of at least one agent")

    def mark[F: Callable[..., Any]](fn: F) -> F:
        return _instrument(fn, "agent", tuple(agents))  # type: ignore[return-value]

    return mark
