"""Node `force_final`: the model kept asking for searches, so make it answer in plain text."""

from app.agent.agents.knowledge import MAX_CALLS_MESSAGE, run_knowledge
from app.agent.nodes.markers import agent_node
from app.agent.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases
from app.routes.chat import _usage_json


@agent_node("knowledge")
async def force_final(state: MultiState) -> MultiState:
    """The model kept asking for searches: one last turn, tools switched off, plain text only."""
    conversation = [*state["conversation"], {"role": "user", "content": MAX_CALLS_MESSAGE}]
    result = await run_knowledge(
        conversation, state.get("model"), all_knowledge_bases(), tool_choice="none"
    )
    return {
        "conversation": conversation,
        "model_calls": state["model_calls"] + 1,
        "last_content": result.content,
        "usage": _usage_json(result),
    }
