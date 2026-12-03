"""Which node is running right now, for logs and spans (never for API responses).

The `@plain_node` / `@agent_node` markers (`workflow/nodes/markers.py`) set `current_node` around each node
run. The trace's span emitter reads it and adds the attributes below to the step spans, and the markers write
one log line per node run. The graph node NAME is also recorded, because it is not the function's name
(the node `analyst` of the supervised graph is run by `propose_action_node`).
"""

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class NodeInfo:
    function: str  # the Python function, e.g. "analyze_node"
    kind: str  # "agent" or "plain"
    agent_roles: tuple[
        str, ...
    ]  # the agents the node runs, e.g. ("analyst",); empty for a plain node
    graph_node: (
        str | None
    )  # the name string registered in the graph, e.g. "analyze"; None outside a graph

    def span_attributes(self) -> dict[str, object]:
        attributes: dict[str, object] = {
            "agent.node.function": self.function,
            "agent.node.kind": self.kind,
        }
        if self.agent_roles:
            attributes["agent.node.agent_role"] = ",".join(self.agent_roles)
        if self.graph_node:
            attributes["agent.node.graph_name"] = self.graph_node
        return attributes


current_node: ContextVar[NodeInfo | None] = ContextVar("current_node", default=None)
