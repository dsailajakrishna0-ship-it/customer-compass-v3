"""Node `force_final`: the model kept asking for searches, so make it answer in plain text."""

from app.agent.agents.knowledge_agent import MAX_CALLS_MESSAGE, run_knowledge_agent
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases
from app.routes.chat import _usage_json


@agent_node("knowledge")
async def force_final_node(state: MultiState) -> MultiState:
    """The model kept asking for searches: one last turn, tools switched off, plain text only."""
    conversation = [*state["conversation"], {"role": "user", "content": MAX_CALLS_MESSAGE}]
    result = await run_knowledge_agent(
        conversation, state.get("model"), all_knowledge_bases(), tool_choice="none"
    )
    return {
        "conversation": conversation,
        "model_calls": state["model_calls"] + 1,
        "last_content": result.content,
        "usage": _usage_json(result),
    }
