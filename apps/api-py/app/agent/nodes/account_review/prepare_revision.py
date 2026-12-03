"""Node `prepare_revision`: count the revision and hand the reviewer's reasons back to the analyst."""

from app.agent.nodes.markers import plain_node
from app.agent.state import AgentState


@plain_node
async def prepare_revision(state: AgentState) -> AgentState:
    return {"revisions": state.get("revisions", 0) + 1, "feedback": state["review"]["reasons"]}
