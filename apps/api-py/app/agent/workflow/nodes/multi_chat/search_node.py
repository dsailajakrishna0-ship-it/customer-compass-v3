"""Node `search`: search the chosen knowledge bases and merge by rank."""

from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.nodes.multi_chat.helpers import stored
from app.agent.workflow.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases
from app.rag.multi_source import TOP_K, search_all


@plain_node
async def search_node(state: MultiState) -> MultiState:
    """Search the chosen knowledge bases (concurrently) and merge by rank. The original question is
    used, not the cleaned one: redacting first would hurt the embedding."""
    chosen = [kb for kb in all_knowledge_bases() if kb.id in state["targets"]]
    found = await search_all(state["question"], chosen, TOP_K)
    return {"found": [stored(c) for c in found]}
