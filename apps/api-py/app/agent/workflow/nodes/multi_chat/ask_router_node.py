"""Node `router`: strategy `route`, a model reads the descriptions and picks the knowledge bases."""

from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import MultiState
from app.rag.knowledge_bases import all_knowledge_bases
from app.rag.multi_source import route_question


@agent_node("router")
async def ask_router_node(state: MultiState) -> MultiState:
    """`route`: a model reads the descriptions and picks the knowledge bases."""
    verdict = await route_question(
        state["question_finding"]["neutralized_text"], all_knowledge_bases(), state.get("model")
    )
    return {
        "targets": verdict.ids,
        "routing": {"strategy": "route", "searched": verdict.ids, "reason": verdict.reason},
        "model_calls": state["model_calls"] + 1,
    }


def after_router(state: MultiState) -> str:
    return "search" if state["targets"] else "respond"  # an explicit "nowhere" skips the search
