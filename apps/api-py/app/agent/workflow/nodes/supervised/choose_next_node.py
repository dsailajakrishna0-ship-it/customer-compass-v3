"""Node `supervisor`: one turn. Work out what is allowed, ask the Supervisor agent when there is a choice."""

import time
from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent import agents
from app.agent.runtime.policies import BudgetExceeded
from app.agent.workflow.nodes.common import ctx_of
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.supervised.rules import FINISH, allowed, summary
from app.agent.workflow.state import SupervisorState
from app.config import get_settings


@agent_node("supervisor")
async def choose_next_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """One turn: work out what is allowed, ask the model when there is a choice, enforce the rules."""
    ctx = ctx_of(config)
    settings = get_settings()
    turns = list(state.get("turns", []))
    if len(turns) >= settings.supervisor_max_turns:
        raise BudgetExceeded(f"turn limit reached ({settings.supervisor_max_turns})")
    ctx.budget.spend()
    started = time.monotonic()
    choices = allowed(state, ctx.limits.max_revisions)
    chosen = choices[0]  # the next step of the fixed pipeline comes first
    source = "code"
    reason = "only one choice allowed" if len(choices) == 1 else ""
    proposed: str | None = None
    query: str | None = None
    if len(choices) > 1:
        proposal, result = await agents.run_supervisor_agent(
            ctx.llm, state["message"], summary(state), choices
        )
        ctx.note_call("supervisor", result)
        if proposal.next is not None and proposal.next in choices:
            chosen, source, reason = proposal.next, "supervisor", proposal.reason
            query = agents.clean_query(proposal.query) if chosen == "researcher" else None
        else:
            proposed = proposal.next
            reason = (
                "the supervisor's answer could not be read; the pipeline's next step was used"
                if proposal.next is None
                else f'"{proposal.next}" is not allowed now; the pipeline\'s next step was used'
            )
    turn: dict[str, Any] = {
        "turn": len(turns) + 1,
        "next": chosen,
        "source": source,
        "reason": reason,
        "allowed": choices,
    }
    if proposed is not None:
        turn["proposed"] = proposed
    if query is not None:
        turn["query"] = query
    turns.append(turn)
    ctx.trace.record("supervisor", "supervisor", ", ".join(choices), f"{chosen}: {reason}", started)
    return {"next": chosen, "turns": turns, "research_query": query or ""}


def after_supervisor(state: SupervisorState) -> str:
    return state.get("next", FINISH)
