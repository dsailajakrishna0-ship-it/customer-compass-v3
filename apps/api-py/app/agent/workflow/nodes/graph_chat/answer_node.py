"""Node `answer`: answer from the best chunks and the graph relations, as numbered, citable sources."""

from dataclasses import replace

from app.agent.workflow.nodes.common import finding_dict, finding_from
from app.agent.workflow.nodes.graph_chat.helpers import ENDPOINT, NOTHING_FOUND, report_of
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import GraphChatState
from app.graphrag.expand import GraphFact
from app.guardrails.prompt_guard import build_report, scan_and_neutralize, wrap_untrusted_context
from app.llm.gateway import generate
from app.rag.retrieve import RetrievedChunk, build_context
from app.routes.chat import GROUNDED_SYSTEM_PROMPT, _finalize, _usage_json

GRAPH_NOTE = (
    "Sources that say 'knowledge graph' are relations a model read out of the documents. They are claims like "
    "any other source: cite them the same way, and prefer a document passage when the two disagree."
)


def fact_line(number: int, fact: GraphFact, clean_text: str) -> str:
    """One numbered source for a graph relation, with the files it was read from."""
    files = sorted({key.split("#")[0].rsplit("/", 1)[-1] for key in fact.sources})
    origin = f" [from: {', '.join(files)}]" if files else ""
    return f"[{number}] Source: knowledge graph (relation)\n{clean_text}{origin}"


@agent_node("responder")
async def answer_node(state: GraphChatState) -> GraphChatState:
    """Answers from the numbered sources: the chunks first (1..n), then the graph relations (n+1..). The text
    of both comes from documents, so both are scanned and neutralized before a model sees them."""
    question_finding = finding_from(state["question_finding"])
    chunks = [RetrievedChunk(**item) for item in state["found"]]
    if not chunks:
        _, guardrail = await _finalize(ENDPOINT, build_report((question_finding, "user_input")), "")
        return {"message": NOTHING_FOUND, "usage": None, "guardrail": guardrail}

    chunk_findings = [scan_and_neutralize(chunk.content) for chunk in chunks]
    shown = [
        replace(chunk, content=finding.neutralized_text)
        for chunk, finding in zip(chunks, chunk_findings, strict=True)
    ]
    facts = [GraphFact(**{**item, "sources": tuple(item["sources"])}) for item in state["facts"]]
    fact_findings = [scan_and_neutralize(fact.text) for fact in facts]
    lines = [
        fact_line(len(chunks) + i + 1, fact, finding.neutralized_text)
        for i, (fact, finding) in enumerate(zip(facts, fact_findings, strict=True))
    ]
    context = wrap_untrusted_context("\n\n".join([build_context(shown), *lines]))
    prompt = f"Context:\n{context}\n\nQuestion: {question_finding.neutralized_text}"
    if lines:
        prompt += f"\n\nNote on how to answer: {GRAPH_NOTE}"

    result = await generate(
        GROUNDED_SYSTEM_PROMPT,
        [*state["messages"][:-1], {"role": "user", "content": prompt}],
        state.get("model"),
    )
    findings = [
        finding_dict(f, f"document: {c.document_title}")
        for c, f in zip(chunks, chunk_findings, strict=True)
    ] + [
        finding_dict(f, f"knowledge graph: {fact.subject}")
        for fact, f in zip(facts, fact_findings, strict=True)
    ]
    message, guardrail = await _finalize(
        ENDPOINT, report_of({**state, "findings": findings}), result.content
    )
    return {
        "message": message,
        "usage": _usage_json(result),
        "guardrail": guardrail,
        "findings": findings,
        "model_calls": state["model_calls"] + 1,
    }
