"""Node `answerer`: the Answerer agent answers a plain question from the evidence, then the output guard."""

import logging
import time

from langchain_core.runnables import RunnableConfig

from app.agent import agents
from app.agent.workflow.nodes.common import ctx_of, evidence_text, finding_from
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.supervised.rules import counted
from app.agent.workflow.state import SupervisorState
from app.guardrails.audit import record_events
from app.guardrails.prompt_guard import add_findings, build_report, scan_output

logger = logging.getLogger("app.agent.supervisor")


@agent_node("answerer")
async def answer_question_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """Answers a plain question from the evidence. The code rule: an answer that cites no evidence label
    that exists is not shown; the fixed "could not find" text replaces it (`grounded` is then False).
    The output guard scans what is left, and detections are audited like the account agent's."""
    ctx = ctx_of(config)
    ctx.budget.spend()
    started = time.monotonic()
    question_finding = finding_from(state["question_finding"])
    question = question_finding.neutralized_text  # the guarded question, as the chat routes use it
    evidence = state["evidence"]
    answer, result = await agents.run_answerer_agent(
        ctx.llm, question, evidence_text(evidence), {item["label"] for item in evidence}
    )
    ctx.note_call("answerer", result)

    company = state.get("company")
    output = scan_output(answer.text, company["name"] if company else None, state["company_names"])
    report = build_report(
        (question_finding, "user_input"),
        *[(finding_from(f), f["location"]) for f in state["findings"]],
    )
    report = add_findings(report, (output, "output: answer"))
    if report.flagged:
        logger.warning("prompt_guard_flagged supervise %s", report.reasons)
        await record_events("agent", report.events)
    ctx.trace.record("agent", "Answerer agent", question, output.neutralized_text, started)
    return {
        "answer": output.neutralized_text,
        "cited": answer.cited,
        "grounded": answer.grounded,
        "flagged": {"flagged": report.flagged, "reasons": report.reasons},
        "ran": counted(state, "answerer"),
    }
