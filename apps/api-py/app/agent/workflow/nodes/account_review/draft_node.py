"""Node `draft`: the Task Drafter agent writes the note, then the output guard scans what the user sees."""

import logging
import time

from langchain_core.runnables import RunnableConfig

from app.agent import agents
from app.agent.workflow.nodes.common import company_of, ctx_of, finding_dict, finding_from
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import AgentState
from app.guardrails.audit import record_events
from app.guardrails.prompt_guard import add_findings, build_report, scan_output

logger = logging.getLogger("app.agent.workflow")


@agent_node("task_drafter")
async def draft_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """The Task Drafter writes the follow-up note, then the output guard scans every text the user
    will see (same cross-customer and leak scan the chat routes use)."""
    ctx = ctx_of(config)
    recommendation = agents.Recommendation(**state["recommendation"])
    company_name = company_of(state)["name"]
    ctx.budget.spend()
    started = time.monotonic()
    task_note, result = await agents.run_task_drafter_agent(ctx.llm, recommendation)
    ctx.note_call("task_drafter", result)
    ctx.trace.record("agent", "Task Drafter agent", recommendation.action, task_note, started)

    names = state["company_names"]
    action = scan_output(recommendation.action, company_name, names)
    rationale = scan_output(recommendation.rationale, company_name, names)
    note = scan_output(task_note, company_name, names)
    report = build_report(
        (finding_from(state["question_finding"]), "user_input"),
        *[(finding_from(f), f["location"]) for f in state["findings"]],
    )
    report = add_findings(
        report,
        (action, "output: recommendation"),
        (rationale, "output: rationale"),
        (note, "output: task note"),
    )
    if report.flagged:
        logger.warning("prompt_guard_flagged agent %s", report.reasons)
        await record_events("agent", report.events)
    return {
        "task_note": task_note,
        "output_findings": {
            "action": finding_dict(action),
            "rationale": finding_dict(rationale),
            "note": finding_dict(note),
        },
        "flagged": {"flagged": report.flagged, "reasons": report.reasons},
    }
