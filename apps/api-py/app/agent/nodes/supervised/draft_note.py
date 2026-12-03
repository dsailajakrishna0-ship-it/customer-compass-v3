"""Node `drafter`: the supervised team's wrapper around the account agent's `draft` node."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.nodes.account_review.draft import draft
from app.agent.nodes.markers import agent_node
from app.agent.nodes.supervised.rules import counted
from app.agent.state import SupervisorState


@agent_node("task_drafter")
async def draft_note(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    update: dict[str, Any] = dict(await draft(state, config))
    update["ran"] = counted(state, "drafter")
    return update  # type: ignore[return-value]
