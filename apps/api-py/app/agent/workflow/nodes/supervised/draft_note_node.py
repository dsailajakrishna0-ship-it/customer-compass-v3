"""Node `drafter`: the supervised team's wrapper around the account agent's `draft` node."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.account_review.draft_node import draft_node
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.supervised.rules import counted
from app.agent.workflow.state import SupervisorState


@agent_node("task_drafter")
async def draft_note_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    update: dict[str, Any] = dict(await draft_node(state, config))
    update["ran"] = counted(state, "drafter")
    return update  # type: ignore[return-value]
