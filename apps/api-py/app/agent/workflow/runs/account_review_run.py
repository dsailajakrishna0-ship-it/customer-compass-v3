"""Entry points of the account follow-up agent: run it, pause it at the gate, resume it.

The graph itself is `app/agent/workflow/graphs/account_review_graph.py`; its nodes are `app/agent/workflow/nodes/account_review/`.
This module is the code around the graph: the per-run context, the limits and the timeout, the pause at the
approval gate and the response shape.

What stays in code, never in a prompt: the step and time limits (`RunBudget`), the guardrails and the rule
that nothing is written here. Creating a task happens only in the separate confirm step (routes/agent.py).
The graph ends at `human_approval` and does not write.
"""

import asyncio
import functools
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.types import Command

from app import tracing
from app.agent import agents
from app.agent.runtime.checkpoint import get_checkpointer, thread_id
from app.agent.runtime.context import RunContext
from app.agent.runtime.policies import AgentLimits, BudgetExceeded, RunBudget
from app.agent.runtime.trace import Trace
from app.agent.workflow.graphs.account_review_graph import (
    build_account_review_graph,
    build_approval_graph,
)
from app.config import get_settings

RECURSION_LIMIT = 30  # LangGraph's own backstop; a normal run takes 9 steps at most

_GRAPH = build_account_review_graph()


def _part_one_graph():
    """Part 1 of the agent for the configured side (`AGENT_IMPL`, Stage 5.5, ADR 0028). The confirm gate
    (part 2) is the same for both."""
    if get_settings().agent_impl == "frameworks":
        from app.frameworks.langchain_agent import build_graph_cached

        return build_graph_cached()
    return _GRAPH


@functools.cache
def _approval_graph(checkpointer: BaseCheckpointSaver):
    return build_approval_graph(checkpointer)


def _response(status: str, trace: Trace, **extra) -> dict:
    return {"route": "agent", "status": status, "trace": trace.to_list(), **extra}


async def run_account_review(
    message: str,
    llm: agents.LlmCall,
    limits: AgentLimits | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> dict:
    """One agent run, as one span (Stage 5.1): every step the Trace records becomes a child span, so
    each run is a trace of its own steps. The result's status and counts are on the run's span."""
    limits = limits or AgentLimits.from_env()
    with tracing.span(
        "agent.run",
        "agent",
        {
            "agent.max_steps": limits.max_steps,
            "agent.timeout_seconds": limits.timeout_seconds,
            "agent.request_chars": len(message),
            "langfuse.observation.input": message if tracing.capture_content() else None,
        },
    ) as span:
        result = await _run_account_review(message, llm, limits, checkpointer)
        span.set(
            {
                "agent.status": result["status"],
                "agent.steps": len(result["trace"]),
                "agent.llm_calls": len(result.get("llmCalls", [])),
                "agent.revisions": result.get("review", {}).get("revisions"),
            }
        )
        if result["status"] in ("timed_out", "budget_exceeded"):
            span.fail(result["status"])
        return result


async def _run_account_review(
    message: str,
    llm: agents.LlmCall,
    limits: AgentLimits,
    checkpointer: BaseCheckpointSaver | None,
) -> dict:
    ctx = RunContext(llm=llm, limits=limits, budget=RunBudget(limits))
    try:
        async with asyncio.timeout(limits.timeout_seconds):
            final = await _part_one_graph().ainvoke(
                {"message": message},
                config={"configurable": {"ctx": ctx}, "recursion_limit": RECURSION_LIMIT},
            )
            if final["status"] == "completed":
                await _pause_at_gate(final, ctx, checkpointer or await get_checkpointer())
    except TimeoutError:
        return _response(
            "timed_out", ctx.trace, message=f"Stopped after {limits.timeout_seconds:.0f}s."
        )
    except BudgetExceeded as exc:
        return _response("budget_exceeded", ctx.trace, message=str(exc))
    return _build_result(final, ctx)


def _thread_config(final: dict[str, Any]) -> dict:
    note = final["output_findings"]["note"]["neutralized_text"]
    return {"configurable": {"thread_id": thread_id(final["company"]["name"], note)}}


async def _pause_at_gate(
    final: dict[str, Any], ctx: RunContext, saver: BaseCheckpointSaver
) -> None:
    """Runs the gate: the run stops at `human_approval` and is saved in Postgres."""
    config = _thread_config(final)
    config["configurable"]["ctx"] = ctx
    await _approval_graph(saver).ainvoke(final, config=config)


async def resume_run(
    company_name: str, note: str, confirm: bool, checkpointer: BaseCheckpointSaver | None = None
) -> dict | None:
    """The user's answer at the gate, as one span (Stage 5.1): whether a paused run was found and what
    was answered. Names and note text are not recorded."""
    with tracing.span("agent.resume", "agent", {"agent.confirm": confirm}) as span:
        result = await _resume_run(company_name, note, confirm, checkpointer)
        span.set({"agent.resumed": result is not None})
        return result


async def _resume_run(
    company_name: str, note: str, confirm: bool, checkpointer: BaseCheckpointSaver | None = None
) -> dict | None:
    """Continues a paused run with the user's answer. Returns what `/agent/confirm` should answer, or
    None when no paused run matches (a restart without a saved run, an edited note, an unknown name),
    in which case the caller writes directly, as it did before 3.2b."""
    graph = _approval_graph(checkpointer or await get_checkpointer())
    config = {"configurable": {"thread_id": thread_id(company_name, note)}}
    snapshot = await graph.aget_state(config)
    if snapshot.next != ("human_approval",):
        return None
    final = await graph.ainvoke(Command(resume={"confirm": confirm}), config=config)
    return final["result"] if confirm else {"status": "declined", "message": "No task was created."}


def _build_result(final: dict[str, Any], ctx: RunContext) -> dict:
    if final["status"] == "company_not_found":
        return _response(
            "company_not_found", ctx.trace, message="Name a company from the CRM to analyze."
        )
    company = final["company"]
    guarded = final["output_findings"]
    return _response(
        "completed",
        ctx.trace,
        company={"id": company["id"], "name": company["name"]},
        evidence=final["evidence"],
        recommendation={
            "action": guarded["action"]["neutralized_text"],
            "rationale": guarded["rationale"]["neutralized_text"],
            "evidence": final["recommendation"]["evidence"],
        },
        review={
            "approved": final["review"]["verdict"] == "approve",
            "verdict": final["review"]["verdict"],
            "reasons": final["review"]["reasons"],
            "revisions": final.get("revisions", 0),
        },
        proposedTask={"companyName": company["name"], "note": guarded["note"]["neutralized_text"]},
        guardrail=final["flagged"],
        llmCalls=ctx.llm_calls,
    )
