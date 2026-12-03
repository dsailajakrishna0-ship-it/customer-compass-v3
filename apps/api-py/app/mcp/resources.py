"""Stage E6 MCP resources: read-only data at a URI, next to the tools.

A tool is something the model *calls* (it can have side effects, so ours are audited and the writing one
is behind a confirmation). A **resource** is something the client *reads*: it has an address (a URI), it
never changes anything, and the application (or the user) decides to attach it to the conversation.

Two resources are offered, both thin wrappers over the CRM code the tools already use (no second copy of
any query):

- `crm://companies`                          the list of companies (a fixed resource)
- `crm://companies/{company_name}/summary`   verified facts for one company (a URI template)

The company name is resolved with the same fuzzy matcher as the tools, so a resource and a tool agree on
which company is meant. Every read is written to the same audit table, under a `resource:` name.
"""

import json

from app.crm.queries import get_company_summary, list_companies
from app.mcp.tools import _log_tool_call, _resolve_company

COMPANIES_URI = "crm://companies"
COMPANY_SUMMARY_URI = "crm://companies/{company_name}/summary"


async def companies_resource_text() -> str:
    """The companies (id and name) as JSON text."""
    companies = await list_companies()
    await _log_tool_call(
        "resource:companies", {}, "executed", f"Listed {len(companies)} company(ies)", None
    )
    return json.dumps(
        {"status": "executed", "companies": [{"id": c.id, "name": c.name} for c in companies]}
    )


async def company_summary_resource_text(company_name: str) -> str:
    """Verified CRM facts for one company as JSON text (the same facts as the get_company_summary tool)."""
    company = await _resolve_company(company_name)
    if company is None:
        message = f'No company matching "{company_name}" was found.'
        await _log_tool_call(
            "resource:company_summary", {"company_name": company_name}, "error", message, None
        )
        return json.dumps({"status": "not_found", "message": message})

    summary = await get_company_summary(company.id)
    assert summary is not None  # the company was just resolved
    await _log_tool_call(
        "resource:company_summary",
        {"company_name": company_name},
        "executed",
        f"Read summary for {summary.name}",
        company.id,
    )
    return json.dumps(
        {
            "status": "executed",
            "company": {
                "id": summary.id,
                "name": summary.name,
                "industry": summary.industry,
                "relationshipStatus": summary.relationship_status,
                "openDeals": [
                    {
                        "name": d.name,
                        "amount": d.amount,
                        "status": d.status,
                        "expectedCloseDate": d.expected_close_date,
                    }
                    for d in summary.open_deals
                ],
                "wonDealsCount": summary.won_deals_count,
                "lostDealsCount": summary.lost_deals_count,
            },
        }
    )
