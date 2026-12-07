"""Node `retrieve`: the best chunks from Qdrant (the existing search, unchanged), and where to go next."""

from dataclasses import asdict

from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import GraphChatState
from app.rag.retrieve import retrieve_relevant_chunks


@plain_node
async def retrieve_node(state: GraphChatState) -> GraphChatState:
    """The same search as `POST /chat/rag` (dense or hybrid, the optional reranker, the similarity floor). Graph
    RAG adds to this search; it never replaces it."""
    chunks = await retrieve_relevant_chunks(state["question"])
    return {"found": [asdict(chunk) for chunk in chunks]}


def after_retrieve(state: GraphChatState) -> str:
    """No chunks, nothing to expand from: go straight to the answer (which says nothing was found)."""
    return "expand" if state["found"] else "answer"
