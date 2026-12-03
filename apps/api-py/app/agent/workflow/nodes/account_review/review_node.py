"""Node `review`: the Reviewer agent checks the proposal; code adds two rules no model can waive."""

import time
from dataclasses import asdict

from langchain_core.runnables import RunnableConfig

from app.agent import agents
from app.agent.workflow.nodes.common import ctx_of, evidence_text
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import AgentState


@agent_node("reviewer")
async def review_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """The Reviewer agent checks the proposal. Code adds two rules no model can waive."""
    ctx = ctx_of(config)
    recommendation = agents.Recommendation(**state["recommendation"])
    labels = {item["label"] for item in state["evidence"]}
    ctx.budget.spend()
    started = time.monotonic()
    verdict, result = await agents.run_reviewer_agent(
        ctx.llm, evidence_text(state["evidence"]), recommendation
    )
    ctx.note_call("reviewer", result)
    unknown = agents.unknown_citations(recommendation, labels)
    if unknown:
        verdict = agents.Review(
            "revise",
            [*verdict.reasons, f"Cited evidence that does not exist: {', '.join(unknown)}"],
        )
    elif not recommendation.evidence:
        verdict = agents.Review("revise", [*verdict.reasons, "No evidence was cited."])
    ctx.trace.record(
        "agent",
        "Reviewer agent",
        recommendation.action,
        f"{verdict.verdict}: {'; '.join(verdict.reasons)}",
        started,
    )
    return {"review": asdict(verdict)}


def after_review(state: AgentState, config: RunnableConfig) -> str:
    """Approved, or out of revisions: go on. Otherwise send the analyst back with the reasons."""
    if state["review"]["verdict"] == "approve":
        return "draft"
    if state.get("revisions", 0) >= ctx_of(config).limits.max_revisions:
        return "draft"
    return "revise"
