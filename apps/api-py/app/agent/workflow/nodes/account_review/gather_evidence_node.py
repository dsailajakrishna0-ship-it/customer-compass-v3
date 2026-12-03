"""Node `evidence`: evidence steps 1 and 2, CRM facts and deals (a tool), then recent interactions (code)."""

import time

from langchain_core.runnables import RunnableConfig

from app.agent.workflow.nodes.common import add_item, company_of, ctx_of
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import AgentState
from app.crm.queries import get_recent_interactions
from app.mcp.tools import get_company_summary_tool

MAX_DEALS, MAX_INTERACTIONS = 3, 5


@plain_node
async def gather_evidence_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """Evidence steps 1 and 2: CRM facts and deals (a tool), then recent interactions (code)."""
    ctx = ctx_of(config)
    name, company_id = company_of(state)["name"], company_of(state)["id"]
    items: list[dict] = []
    findings: list[dict] = []

    ctx.budget.spend()
    started = time.monotonic()
    summary = await get_company_summary_tool(name)
    company = summary.get("company", {})
    add_item(
        items,
        findings,
        "CRM facts",
        f"{company.get('name')}: industry {company.get('industry')}, status {company.get('relationshipStatus')}, "
        f"{company.get('wonDealsCount')} won / {company.get('lostDealsCount')} lost deals.",
        "tool: get_company_summary",
        scan=False,
    )
    for deal in company.get("openDeals", [])[:MAX_DEALS]:
        add_item(
            items,
            findings,
            "open deal",
            f"{deal['name']}, {deal['amount']}, expected close {deal['expectedCloseDate']}.",
            "tool: get_company_summary",
            scan=False,
        )
    ctx.trace.record("tool", "get_company_summary", name, f"{len(items)} evidence item(s)", started)

    ctx.budget.spend()
    started = time.monotonic()
    interactions = await get_recent_interactions(company_id, MAX_INTERACTIONS)
    before = len(items)
    for item in interactions:
        add_item(
            items,
            findings,
            f"{item.interaction_type} {item.occurred_at[:10]}",
            f"{item.subject}: {item.summary}",
            f"interaction: {item.subject}",
            scan=True,
        )
    ctx.trace.record(
        "code", "get_recent_interactions", name, f"{len(items) - before} interaction(s)", started
    )
    return {"evidence": items, "findings": findings}
