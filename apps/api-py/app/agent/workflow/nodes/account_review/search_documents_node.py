"""Node `documents`: evidence step 3, search the ingested documents for this company."""

import time

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.common import add_item, company_of, ctx_of
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import AgentState
from app.mcp.tools import search_documents_tool

MAX_DOCS = 3


@plain_node
async def search_documents_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """Evidence step 3: search the ingested documents for this company."""
    ctx = ctx_of(config)
    name = company_of(state)["name"]
    items = list(state["evidence"])
    findings = list(state["findings"])

    ctx.budget.spend()
    started = time.monotonic()
    docs = await search_documents_tool("recent history, requests and open issues", name)
    before = len(items)
    for doc in docs.get("results", [])[:MAX_DOCS]:
        add_item(
            items,
            findings,
            f"document: {doc['title']}",
            doc["content"],
            f"document: {doc['title']}",
            scan=True,
        )
    ctx.trace.record(
        "tool", "search_documents", name, f"{len(items) - before} document chunk(s)", started
    )
    return {"evidence": items, "findings": findings}
