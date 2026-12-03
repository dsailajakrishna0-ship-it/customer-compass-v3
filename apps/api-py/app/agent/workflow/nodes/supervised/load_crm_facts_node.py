"""Node `crm_facts`: identify the customer and load its facts, deals and interactions."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.account_review.classify_node import classify_node
from app.agent.workflow.nodes.account_review.gather_evidence_node import gather_evidence_node
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.nodes.supervised.rules import counted, is_answer_mode
from app.agent.workflow.state import SupervisorState


@plain_node
async def load_crm_facts_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """Identify the customer and load its facts, deals and interactions (the account agent's two nodes)."""
    update: dict[str, Any] = dict(await classify_node(state, config))
    if is_answer_mode(state):
        update["status"] = "completed"  # no customer named is fine for a plain question
    if update.get("company"):
        merged: dict[str, Any] = {**state, **update}
        update.update(await gather_evidence_node(merged, config))  # type: ignore[arg-type]
    else:
        update.update({"evidence": [], "findings": []})  # the researcher adds to these
    update["ran"] = counted(state, "crm_facts")
    return update  # type: ignore[return-value]
