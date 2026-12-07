"""The Multimodal RAG chat graph (`POST /chat/images`, E8, ADR 0050): the document search plus the pictures.

    START -> guard -> retrieve -> look -> answer -> END
                          \\-- (no image found) --^

- `retrieve`: the best document chunks (the existing search, unchanged) and the best image captions, from the
  collection the images were ingested into; the image search fails open;
- `look`: a vision model reads the best one or two pictures again with the question; skipped when no image was found
  and failing open;
- `answer`: one text model call over the numbered sources (chunks, then images with their captions and readings).

The NAME STRINGS ("guard", "retrieve", ...) are not Python names; they appear in graph dumps, traces and tests,
so do not rename them (see docs/agents-and-nodes.md). Only the functions may change.
"""

from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.workflow.nodes.image_chat.answer_node import answer_node
from app.agent.workflow.nodes.image_chat.guard_node import guard_node
from app.agent.workflow.nodes.image_chat.look_node import look_node
from app.agent.workflow.nodes.image_chat.retrieve_node import after_retrieve, retrieve_node
from app.agent.workflow.state import ImageChatState

# graph node name (persisted in traces and dumps: do not rename) -> the function that runs it
NODES: dict[str, Any] = {
    "guard": guard_node,
    "retrieve": retrieve_node,
    "look": look_node,
    "answer": answer_node,
}


@lru_cache(maxsize=1)
def build_image_chat_graph():
    """The shape is declared here, in one place."""
    graph = StateGraph(ImageChatState)
    for name, node in NODES.items():
        graph.add_node(name, node)

    graph.add_edge(START, "guard")
    graph.add_edge("guard", "retrieve")
    graph.add_conditional_edges("retrieve", after_retrieve, ["look", "answer"])
    graph.add_edge("look", "answer")
    graph.add_edge("answer", END)
    return graph.compile()
