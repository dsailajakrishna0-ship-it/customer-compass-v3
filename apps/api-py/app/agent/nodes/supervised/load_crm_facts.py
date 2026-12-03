"""Node `crm_facts`: identify the customer and load its facts, deals and interactions."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.nodes.account_review.classify import classify
from app.agent.nodes.account_review.gather_evidence import gather_evidence
from app.agent.nodes.markers import plain_node
from app.agent.nodes.supervised.rules import counted, is_answer_mode
from app.agent.state import SupervisorState


@plain_node
async def load_crm_facts(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """Identify the customer and load its facts, deals and interactions (the account agent's two nodes)."""
    update: dict[str, Any] = dict(await classify(state, config))
    if is_answer_mode(state):
        update["status"] = "completed"  # no customer named is fine for a plain question
    if update.get("company"):
        merged: dict[str, Any] = {**state, **update}
        update.update(await gather_evidence(merged, config))  # type: ignore[arg-type]
    else:
        update.update({"evidence": [], "findings": []})  # the researcher adds to these
    update["ran"] = counted(state, "crm_facts")
    return update  # type: ignore[return-value]
