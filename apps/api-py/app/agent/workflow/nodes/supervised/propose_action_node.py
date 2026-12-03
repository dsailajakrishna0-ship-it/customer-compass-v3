"""Node `analyst`: the supervised team's wrapper around the account agent's `analyze` node."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.account_review.analyze_node import analyze_node
from app.agent.workflow.nodes.account_review.prepare_revision_node import prepare_revision_node
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.supervised.rules import counted
from app.agent.workflow.state import SupervisorState


@agent_node("analyst")
async def propose_action_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """The analyst proposes (or, after a "revise", proposes again with the reviewer's reasons)."""
    update: dict[str, Any] = {}
    current: dict[str, Any] = dict(state)
    if "recommendation" in state:
        update.update(
            await prepare_revision_node(state)
        )  # revisions + 1 and the reviewer's reasons
        current.update(update)
    update.update(await analyze_node(current, config))
    update["rec_version"] = state.get("rec_version", 0) + 1
    update["ran"] = counted(state, "analyst")
    return update  # type: ignore[return-value]
