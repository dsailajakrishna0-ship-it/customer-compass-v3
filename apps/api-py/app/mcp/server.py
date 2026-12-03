"""The FastMCP server: the four CRM tools (MCP, Stage 2.2), plus two resources and two prompts (E6).

Run as its own long-lived service: `python -m app.mcp.server` (the `mcp-fastmcp` container). The tool
bodies live in app/mcp/tools.py and call the same CRM and retrieval code as the API. A second server
with the same tools, in Java, lives in services/mcp-java; contracts/mcp-tools.json says what both must do.
"""

import asyncio

from mcp.server.mcpserver import MCPServer

from app.mcp.prompts import account_review_prompt, followup_draft_prompt
from app.mcp.resources import (
    COMPANIES_URI,
    COMPANY_SUMMARY_URI,
    companies_resource_text,
    company_summary_resource_text,
)
from app.mcp.tools import (
    create_followup_task_tool,
    get_company_summary_tool,
    get_open_deals_tool,
    search_documents_tool,
)

# MCP server: exposes CRM tools to the model over streamable HTTP
server = MCPServer(name="customer-compass-tools")


@server.tool()
async def get_company_summary(company_name: str) -> dict:
    """Get verified CRM facts for a company: industry, relationship status,
    open deals, and won/lost deal counts."""
    return await get_company_summary_tool(company_name)


@server.tool()
async def get_open_deals(company_name: str) -> dict:
    """Get only the open deals for a company (name, amount, status, expected
    close date)."""
    return await get_open_deals_tool(company_name)


@server.tool()
async def search_documents(query: str, company_name: str | None = None) -> dict:
    """Search CRM interaction documents (emails, calls, support tickets,
    meeting notes) semantically. Optionally scope to one company."""
    return await search_documents_tool(query, company_name)


@server.tool()
async def create_followup_task(company_name: str, note: str, confirm: bool = False) -> dict:
    """Propose (confirm=false, the default) or create (confirm=true) a
    follow-up task for a company. Only pass confirm=true after the user has
    explicitly confirmed the proposed task in their latest message."""
    return await create_followup_task_tool(company_name, note, confirm)


# Resources (E6): read-only data at a URI. The client reads them; the model does not call them.
@server.resource(
    COMPANIES_URI,
    name="companies",
    description="The companies in the CRM (id and name).",
    mime_type="application/json",
)
async def companies_resource() -> str:
    return await companies_resource_text()


@server.resource(
    COMPANY_SUMMARY_URI,
    name="company_summary",
    description="Verified CRM facts for one company: industry, relationship status, open deals.",
    mime_type="application/json",
)
async def company_summary_resource(company_name: str) -> str:
    return await company_summary_resource_text(company_name)


# Prompts (E6): reusable templates the person picks. No model is called here.
@server.prompt(name="account_review", description="Review one account using only tool results.")
def account_review(company_name: str) -> str:
    return account_review_prompt(company_name)


@server.prompt(
    name="followup_draft",
    description="Draft a follow-up for a goal and propose (not create) a task.",
)
def followup_draft(company_name: str, goal: str) -> str:
    return followup_draft_prompt(company_name, goal)


def main() -> None:
    from mcp.server.transport_security import TransportSecuritySettings

    from app.config import get_settings
    from app.logs import configure_logging

    configure_logging()
    settings = get_settings()
    asyncio.run(
        server.run_streamable_http_async(
            host=settings.mcp_server_host,
            port=settings.mcp_server_port,
            # only these Host headers are accepted (protects a local server from DNS rebinding)
            transport_security=TransportSecuritySettings(
                enable_dns_rebinding_protection=True,
                allowed_hosts=[
                    h.strip() for h in settings.mcp_allowed_hosts.split(",") if h.strip()
                ],
            ),
        )
    )


if __name__ == "__main__":
    main()
