# ADR 0047: MCP resources and prompts on the existing server; LangChain adapters stay client-side and in the lab

- **Status:** Accepted
- **Date:** 2026-12-03
- **Roadmap sub-stage:** E6.1, E6.2, E6.5 ([stage guide](../stages/E6-mcp-capabilities.md))

## Context

The server offered tools only. MCP also defines resources (read-only data the application reads) and prompts (templates the person picks). We also wanted to know what LangChain and LangGraph offer for MCP.

## Decision

1. **Two resources** on the existing server: `crm://companies` and the template `crm://companies/{company_name}/summary`. They call the same CRM code as the tools (same name matching), are scoped by company, contain no write SQL, and are audited as `resource:*`.
2. **Two prompts**, `account_review` and `followup_draft`. They return messages only (no model call), repeat the existing untrusted-context rule, and say to propose, never create, a task.
3. **Tool contract unchanged.** `contracts/mcp-tools.json` covers tools only, so adding resources and prompts changes nothing there.
4. **LangChain MCP adapters are a client library**: `langchain-mcp-adapters` converts a server's tools, resources and prompts for a LangGraph agent; it does not build servers. We show it in `comparisons/mcp-client/withLangGraph/` only.
5. **Version split.** The API uses `mcp` 2.3.0 (`MCPServer`); the adapters need `mcp` 1.x (the 1.x class was `FastMCP`). They cannot share an environment, so the adapters are not in `apps/api-py/pyproject.toml` or `uv.lock`. The lab has its own pins.
6. **Sampling, elicitation and roots** are not built. We only confirmed the SDK has the APIs.

## Consequences

- The tools-only gap is closed with little code, and every read still passes the audit log.
- The adapter test uses a stand-in 1.x server, not our 2.x server, so protocol compatibility between the two is assumed from the standard, not proven by a test.
- The SDK declares all three server capabilities even when nothing is registered, so a capability declaration is not evidence; tests check the lists.
- The Java edition needs the same stage later.

## How this was checked

`tests/test_mcp_capabilities.py` (real server, real client, real local port); live run listing 4 tools, 1 resource, 1 template and 2 prompts and reading real data; `comparisons/tests/test_mcp_client.py` (3 tests). Not checked: a real MCP client application, and sampling, elicitation or roots at run time.
