"""Node `researcher`: search every knowledge base for background (E1)."""

import time

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.common import add_item, ctx_of
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.nodes.supervised.rules import RESEARCH_CHUNKS, counted
from app.agent.workflow.state import SupervisorState
from app.rag.knowledge_bases import all_knowledge_bases
from app.rag.multi_source import search_all


@plain_node
async def research_node(state: SupervisorState, config: RunnableConfig) -> SupervisorState:
    """Search every knowledge base for background; chunks already in the evidence are skipped. A second
    visit also looks for what the reviewer found missing."""
    ctx = ctx_of(config)
    ctx.budget.spend()
    started = time.monotonic()
    query = state["message"]
    review = state.get("review")
    if state.get("research_query"):
        query = state["research_query"]  # the supervisor wrote its own search words
    elif review and review["reasons"]:
        query = f"{query} {' '.join(review['reasons'])}"
    found = await search_all(query, all_knowledge_bases(), RESEARCH_CHUNKS)
    items = list(state["evidence"])
    findings = list(state["findings"])
    existing = {item["text"] for item in items}
    added = 0
    for kb_chunk in found:
        text = kb_chunk.chunk.content
        if text in existing:
            continue
        title = f"[{kb_chunk.knowledge_base}] {kb_chunk.chunk.document_title}"
        add_item(items, findings, f"document: {title}", text, f"document: {title}", scan=True)
        existing.add(text)
        added += 1
    sources = sorted({c.knowledge_base for c in found})
    ctx.trace.record(
        "tool", "search_knowledge_bases", query, f"{added} new chunk(s) from {sources}", started
    )
    return {"evidence": items, "findings": findings, "ran": counted(state, "researcher")}
