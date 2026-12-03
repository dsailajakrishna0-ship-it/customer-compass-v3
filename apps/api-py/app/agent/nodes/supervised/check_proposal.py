"""Node `reviewer`: the supervised team's wrapper around the account agent's `review` node."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.nodes.account_review.review import review
from app.agent.nodes.markers import agent_node
from app.agent.nodes.supervised.rules import counted
from app.agent.state import SupervisorState


@agent_node("reviewer")
async def check_proposal(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    update: dict[str, Any] = dict(await review(state, config))
    update["review_version"] = state.get("rec_version", 0)
    update["ran"] = counted(state, "reviewer")
    return update  # type: ignore[return-value]
