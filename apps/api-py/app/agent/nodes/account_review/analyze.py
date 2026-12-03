"""Node `analyze`: the Analyst agent proposes a next action."""

import time
from dataclasses import asdict

from langchain_core.runnables import RunnableConfig

from app.agent import agents
from app.agent.nodes.common import ctx_of, evidence_text
from app.agent.nodes.markers import agent_node
from app.agent.state import AgentState


@agent_node("analyst")
async def analyze(state: AgentState, config: RunnableConfig) -> AgentState:
    """The Analyst agent proposes a next action (again, with the reviewer's reasons, on a revision)."""
    ctx = ctx_of(config)
    revisions = state.get("revisions", 0)
    ctx.budget.spend()
    started = time.monotonic()
    recommendation, result = await agents.run_analyst(
        ctx.llm, evidence_text(state["evidence"]), state.get("feedback")
    )
    ctx.note_call("analyst", result)
    ctx.trace.record(
        "agent",
        "Analyst agent" + (" (revision)" if revisions else ""),
        f"{len(state['evidence'])} evidence item(s)",
        recommendation.action,
        started,
    )
    return {"recommendation": asdict(recommendation)}
