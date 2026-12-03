"""Node `plan_all`: strategy `all`, no decision, every knowledge base."""

from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases


@plain_node
async def plan_all_node(state: MultiState) -> MultiState:
    """`all`: no decision, every knowledge base."""
    ids = [kb.id for kb in all_knowledge_bases()]
    return {"targets": ids, "routing": {"strategy": "all", "searched": ids}}
