"""Node `respond`: strategies `route` and `all`, answer from the merged sources."""

from app.agent.workflow.nodes.common import finding_dict, finding_from
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.nodes.multi_chat.helpers import (
    ENDPOINT,
    NOTHING_FOUND,
    answer_hints,
    kb_chunk,
    labelled,
    report_of,
)
from app.agent.workflow.state import MultiState
from app.guardrails.prompt_guard import build_report, scan_and_neutralize, wrap_untrusted_context
from app.llm.gateway import generate
from app.rag.retrieve import build_context
from app.routes.chat import GROUNDED_SYSTEM_PROMPT, _finalize, _usage_json


@agent_node("responder")
async def respond_node(state: MultiState) -> MultiState:
    """`route` and `all`: answer from the merged sources (or say that nothing was found)."""
    found = [kb_chunk(item) for item in state["found"]]
    question_finding = finding_from(state["question_finding"])
    if not found:
        _, guardrail = await _finalize(ENDPOINT, build_report((question_finding, "user_input")), "")
        return {"message": NOTHING_FOUND, "usage": None, "guardrail": guardrail}
    findings = [scan_and_neutralize(c.chunk.content) for c in found]
    shown = [labelled(c, f.neutralized_text) for c, f in zip(found, findings, strict=True)]
    context = wrap_untrusted_context(build_context(shown))
    prompt = f"Context:\n{context}\n\nQuestion: {question_finding.neutralized_text}"
    if hints := answer_hints(found):
        prompt += f"\n\nNote on how to answer: {hints}"
    result = await generate(
        GROUNDED_SYSTEM_PROMPT,
        [*state["messages"][:-1], {"role": "user", "content": prompt}],
        state.get("model"),
    )
    chunk_findings = [
        finding_dict(f, f"document: {c.chunk.document_title}")
        for c, f in zip(found, findings, strict=True)
    ]
    report = report_of({**state, "findings": chunk_findings})
    message, guardrail = await _finalize(ENDPOINT, report, result.content)
    return {
        "message": message,
        "usage": _usage_json(result),
        "guardrail": guardrail,
        "findings": chunk_findings,
        "model_calls": state["model_calls"] + 1,
    }
