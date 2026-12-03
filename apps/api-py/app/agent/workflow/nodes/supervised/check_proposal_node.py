"""Node `reviewer`: the supervised team's wrapper around the account agent's `review` node."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.account_review.review_node import review_node
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.supervised.rules import counted
from app.agent.workflow.state import SupervisorState


@agent_node("reviewer")
async def check_proposal_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    update: dict[str, Any] = dict(await review_node(state, config))
    update["review_version"] = state.get("rec_version", 0)
    update["ran"] = counted(state, "reviewer")
    return update  # type: ignore[return-value]
