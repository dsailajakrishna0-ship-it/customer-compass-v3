"""The multi-source chat graph (`POST /chat/multi`, E1.2, ADR 0030): three strategies as one graph.

- `route`: a router model picks which knowledge bases to search, then `respond` answers;
- `all`: search every knowledge base, then `respond`;
- `agent`: a tool-calling agent chooses where and how often to search: a visible cycle
  `agent_turn` -> `run_tools` -> `agent_turn`, then `finish`.

The NAME STRINGS ("guard", "router", ...) are not Python names; they appear in graph dumps and tests, so do
not rename them (see docs/agents-and-nodes.md). Only the functions may change.
"""

from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.nodes.multi_chat.agent_turn import after_agent_turn, agent_turn
from app.agent.nodes.multi_chat.ask_router import after_router, ask_router
from app.agent.nodes.multi_chat.finish import finish
from app.agent.nodes.multi_chat.force_final import force_final
from app.agent.nodes.multi_chat.guard import by_strategy, guard
from app.agent.nodes.multi_chat.plan_all import plan_all
from app.agent.nodes.multi_chat.respond import respond
from app.agent.nodes.multi_chat.run_tools import after_tools, run_tools
from app.agent.nodes.multi_chat.search import search
from app.agent.state import MultiState

# graph node name (persisted in traces and dumps: do not rename) -> the function that runs it
NODES: dict[str, Any] = {
    "guard": guard,
    "router": ask_router,
    "plan_all": plan_all,
    "search": search,
    "respond": respond,
    "agent_turn": agent_turn,
    "run_tools": run_tools,
    "force_final": force_final,
    "finish": finish,
}


@lru_cache(maxsize=1)
def build_graph():
    """The three strategies as one graph. The shape is declared here, in one place."""
    graph = StateGraph(MultiState)
    for name, node in NODES.items():
        graph.add_node(name, node)

    graph.add_edge(START, "guard")
    graph.add_conditional_edges("guard", by_strategy, ["router", "plan_all", "agent_turn"])
    # route and all: decide (or not), search, answer
    graph.add_conditional_edges("router", after_router, ["search", "respond"])
    graph.add_edge("plan_all", "search")
    graph.add_edge("search", "respond")
    graph.add_edge("respond", END)
    # agent: a cycle, with a limit
    graph.add_conditional_edges("agent_turn", after_agent_turn, ["run_tools", "finish"])
    graph.add_conditional_edges("run_tools", after_tools, ["agent_turn", "force_final"])
    graph.add_edge("force_final", "finish")
    graph.add_edge("finish", END)
    return graph.compile()
