"""Entry point of the supervised run: the context, limits and timeout around `workflow/graphs/supervised_graph.py`.

A supervised run has the account agent's response shape plus a `supervisor` object holding every decision.
It never writes: a completed follow-up pauses at the same approval gate, and `POST /agent/confirm` resumes it.
"""

import asyncio
import time
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver

from app import tracing
from app.agent import agents
from app.agent.runtime.checkpoint import get_checkpointer
from app.agent.runtime.context import RunContext
from app.agent.runtime.policies import AgentLimits, BudgetExceeded, RunBudget
from app.agent.workflow.graphs.supervised_graph import build_supervised_graph
from app.agent.workflow.nodes.supervised.rules import is_answer_mode, mode_of
from app.agent.workflow.runs import account_review_run
from app.config import get_settings

STEPS_PER_TURN = 4  # the specialists' own steps are budgeted at this many per supervisor turn
RECURSION_LIMIT = 100  # LangGraph's own backstop; the turn limit is the real bound

_GRAPH = build_supervised_graph()


def _answered(final: dict[str, Any], ctx: RunContext) -> dict:
    """The response of a plain question: the answer, the evidence and the items it cited, the guard's
    report and the decisions. There is no proposed task and no gate."""
    cited = set(final.get("cited", []))
    ctx.trace.record("gate", "answer_ready", "no task needed", "answered", time.monotonic())
    return account_review_run._response(
        "answered",
        ctx.trace,
        message=final["answer"],
        grounded=final["grounded"],
        evidence=final["evidence"],
        citations=[item for item in final["evidence"] if item["label"] in cited],
        guardrail=final["flagged"],
        llmCalls=ctx.llm_calls,
    )


def _view(final: dict[str, Any]) -> dict:
    turns = final.get("turns", [])
    model_decisions = sum(1 for t in turns if t["source"] == "supervisor")
    return {
        "turns": turns,
        "modelDecisions": model_decisions,
        "codeDecisions": len(turns) - model_decisions,
    }


async def run_supervised(
    message: str,
    llm: agents.LlmCall,
    limits: AgentLimits | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> dict:
    """One supervised run, as one span (Stage 5.1), with the account agent's response shape plus a
    `supervisor` object holding every decision. It never writes: a completed run pauses at the same
    approval gate, and `POST /agent/confirm` resumes it."""
    limits = limits or AgentLimits.from_env()
    with tracing.span(
        "agent.supervise",
        "agent",
        {
            "agent.max_steps": limits.max_steps,
            "agent.timeout_seconds": limits.timeout_seconds,
            "agent.request_chars": len(message),
            "langfuse.observation.input": message if tracing.capture_content() else None,
        },
    ) as span:
        result = await _run(message, llm, limits, checkpointer)
        decisions = result.get("supervisor", {})
        span.set(
            {
                "agent.status": result["status"],
                "agent.steps": len(result["trace"]),
                "agent.llm_calls": len(result.get("llmCalls", [])),
                "agent.supervisor_turns": len(decisions.get("turns", [])),
            }
        )
        if result["status"] in ("timed_out", "budget_exceeded"):
            span.fail(result["status"])
        return result


async def _run(
    message: str, llm: agents.LlmCall, limits: AgentLimits, checkpointer: BaseCheckpointSaver | None
) -> dict:
    # the step budget counts the specialists' steps; the turn limit counts the supervisor's turns
    budget_limits = AgentLimits(
        max_steps=get_settings().supervisor_max_turns * STEPS_PER_TURN,
        timeout_seconds=limits.timeout_seconds,
        max_revisions=limits.max_revisions,
    )
    ctx = RunContext(llm=llm, limits=limits, budget=RunBudget(budget_limits))
    try:
        async with asyncio.timeout(limits.timeout_seconds):
            final = await _GRAPH.ainvoke(
                {"message": message, "mode": mode_of(message)},
                config={"configurable": {"ctx": ctx}, "recursion_limit": RECURSION_LIMIT},
            )
            if final["status"] == "completed" and not is_answer_mode(final):
                await account_review_run._pause_at_gate(
                    final, ctx, checkpointer or await get_checkpointer()
                )
    except TimeoutError:
        return account_review_run._response(
            "timed_out", ctx.trace, message=f"Stopped after {limits.timeout_seconds:.0f}s."
        )
    except BudgetExceeded as exc:
        return account_review_run._response("budget_exceeded", ctx.trace, message=str(exc))
    result = (
        _answered(final, ctx)
        if is_answer_mode(final)
        else account_review_run._build_result(final, ctx)
    )
    result["supervisor"] = _view(final)
    return result
