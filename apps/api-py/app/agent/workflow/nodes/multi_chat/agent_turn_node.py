"""Node `agent_turn`: strategy `agent`, one model turn with the search tool on offer."""

from dataclasses import asdict

from app.agent.agents.knowledge_agent import MAX_CALLS_PER_REPLY, run_knowledge_agent
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases
from app.routes.chat import _assistant_tool_message, _usage_json


@agent_node("knowledge")
async def agent_turn_node(state: MultiState) -> MultiState:
    """`agent`: one model turn with the search tool on offer. The model may answer, or ask to search."""
    result = await run_knowledge_agent(
        state["conversation"], state.get("model"), all_knowledge_bases()
    )
    update: MultiState = {
        "rounds": state["rounds"] + 1,
        "model_calls": state["model_calls"] + 1,
        "last_content": result.content,
        "pending_calls": [],
    }
    if result.tool_calls:
        calls = result.tool_calls[:MAX_CALLS_PER_REPLY]
        update["pending_calls"] = [asdict(c) for c in calls]
        update["conversation"] = [
            *state["conversation"],
            _assistant_tool_message(result.content, calls),
        ]
    else:
        update["usage"] = _usage_json(result)  # the answer: this call's footer
    return update


def after_agent_turn(state: MultiState) -> str:
    return "run_tools" if state["pending_calls"] else "finish"
