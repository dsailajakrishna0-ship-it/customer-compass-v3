"""The Graph RAG chat graph (`POST /chat/graph`, E7, ADR 0049): the document search plus the relations around it.

    START -> guard -> retrieve -> expand -> answer -> END
                          \\-- (no chunks) --------^

- `retrieve`: the best chunks from Qdrant, with the existing search (unchanged);
- `expand`: the entities those chunks mention and the relations around them, from Neo4j; fails open;
- `answer`: one model call over the numbered sources (chunks, then graph relations).

The NAME STRINGS ("guard", "retrieve", ...) are not Python names; they appear in graph dumps, traces and tests,
so do not rename them (see docs/agents-and-nodes.md). Only the functions may change.
"""

from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.workflow.nodes.graph_chat.answer_node import answer_node
from app.agent.workflow.nodes.graph_chat.expand_node import expand_node
from app.agent.workflow.nodes.graph_chat.guard_node import guard_node
from app.agent.workflow.nodes.graph_chat.retrieve_node import after_retrieve, retrieve_node
from app.agent.workflow.state import GraphChatState

# graph node name (persisted in traces and dumps: do not rename) -> the function that runs it
NODES: dict[str, Any] = {
    "guard": guard_node,
    "retrieve": retrieve_node,
    "expand": expand_node,
    "answer": answer_node,
}


@lru_cache(maxsize=1)
def build_graph_chat_graph():
    """The shape is declared here, in one place."""
    graph = StateGraph(GraphChatState)
    for name, node in NODES.items():
        graph.add_node(name, node)

    graph.add_edge(START, "guard")
    graph.add_edge("guard", "retrieve")
    graph.add_conditional_edges("retrieve", after_retrieve, ["expand", "answer"])
    graph.add_edge("expand", "answer")
    graph.add_edge("answer", END)
    return graph.compile()
