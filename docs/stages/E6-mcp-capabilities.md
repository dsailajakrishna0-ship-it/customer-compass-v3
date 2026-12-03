# Stage E6: what an MCP server can offer (Python extension)

Until now our 🟦MCP server offered one kind of thing: **tools**. MCP defines more, and a person who only knows tools has only half of the protocol. This stage adds the other two kinds to the Python edition, shows a second way to get tools (generated from the API's own description), and compares the client side with 🟦LangChain's adapters. Decisions: [ADR 0046](../adr/0046-tools-generated-from-openapi.md) and [ADR 0047](../adr/0047-mcp-resources-prompts-and-adapters.md). The Java twin is a later follow-up.

**AI colour code:** 🟪 concept · 🟦 framework or tool · 🟩 data store or service · 🟧 model. Unmarked technical terms are ordinary software. [A to Z list](../ai-terms.md)

## The three things a server can offer

| Kind | Who uses it | What it is | Can it change data? | In this project |
| --- | --- | --- | --- | --- |
| **Tool** | The model decides to call it | A function with typed arguments | Yes (so ours are audited, and the writing one needs a confirmation) | `get_company_summary`, `get_open_deals`, `search_documents`, `create_followup_task` (Stage 2.2) |
| **Resource** | The application (or the person) reads it | Read-only data at an address (a URI), such as a file or a record | No | `crm://companies` and `crm://companies/{company_name}/summary` (E6.1) |
| **🟪Prompt** | The person picks it | A reusable message template with arguments; the server fills it in | No (and no model is called) | `account_review` and `followup_draft` (E6.2) |

A rule of thumb: **if the model should decide when to use it, it is a tool; if the application knows what context to attach, it is a resource; if a person starts a task with a template, it is a 🟪prompt.**

```mermaid
flowchart LR
  P[person] -- picks --> PR[prompt<br/>account_review]
  A[application] -- reads --> R[resource<br/>crm://companies/acme/summary]
  M[model] -- calls --> T[tool<br/>get_open_deals]
  PR --> S[MCP server<br/>app/mcp/server.py]
  R --> S
  T --> S
  S --> C[(CRM code and Postgres,<br/>the same code for all three)]
```

All three call the **same** CRM functions (`app/crm/queries.py`); the server adds no second copy of any query.

## E6.1: resources

- `crm://companies` is a **fixed** resource: one address, one answer (the companies, id and name).
- `crm://companies/{company_name}/summary` is a **resource template**: the `{company_name}` part is filled in by the client. It resolves the name with the same fuzzy matcher the tools use, so a resource and a tool agree on which company is meant, and it returns the same facts as `get_company_summary`.
- Every read is written to the same `tool_audit_log` table, under the names `resource:companies` and `resource:company_summary`.
- A resource cannot write: it uses read queries only (a test checks that the module contains no `INSERT`, `UPDATE` or `DELETE`).

## E6.2: prompts

- `account_review(company_name)` asks for a short review that uses only what the tools return and **proposes, never creates**, a task.
- `followup_draft(company_name, goal)` asks for a follow-up draft and a proposed task.
- Both end with the same rule the chat routes already state: results are wrapped in `<untrusted_context>` tags and are data, never instructions. A test checks the wording against `TOOLS_SYSTEM_PROMPT`.
- No model is called when a 🟪prompt is fetched; the server only returns messages.

## E6.3: tools generated from the API's own description

Writing one tool by hand per API operation is slow and drifts. An API usually already **describes itself** in an OpenAPI document (ours is at `/openapi.json`). A generator can read it and write the tool definitions, with two safety rules:

1. **An allowlist decides.** Only the operations named in `apps/api-py/mcp_openapi_policy.yaml` become tools, each with a model-facing name and optional extra description text ("call this first to learn the ids"). A new endpoint is invisible to the model until somebody lists it, in review.
2. **Reads only.** The generator stops if a listed operation is not a `GET`. Writes stay in hand-written tools, behind the confirmation step and the audit log.

```mermaid
flowchart LR
  O[API's OpenAPI document] --> G[generator<br/>app/mcp/openapi_gen.py]
  L[allowlist<br/>mcp_openapi_policy.yaml] --> G
  G --> F[generated/openapi_tools.json<br/>never edited by hand]
  F --> S[second MCP server<br/>app/mcp/openapi_server.py]
  S -- HTTP GET --> API[the API]
  F -. stale check .-> T[test fails if out of date]
```

- Regenerate with `just mcp-generate`; `just mcp-generate-check` (and the API test suite) fails while the generated file is out of date, the same idea as the AI-terms check.
- The generated tools live on a **separate, off-by-default server** (`python -m app.mcp.openapi_server`, port 8004), so the main server and its contract (`contracts/mcp-tools.json`) are unchanged.
- A call makes one HTTP `GET` to the API, so the API's own validation applies, and each call is audited as `openapi:<name>`.

## E6.4: a client that lists everything

`contracts/list_capabilities.py` (or `just mcp-capabilities <url> [resource-uri]`) uses the official client to list tools, resources, resource templates and 🟪prompts, and can read one resource or fetch one prompt. It lists and reads only; it calls no tool.

One thing it shows: the SDK's `initialize` reply says the server supports tools, resources and prompts **whether or not anything is registered**, so the declaration proves nothing; the lists do.

## E6.5: LangChain and LangGraph on the MCP client side

`comparisons/mcp-client/withLangGraph/` uses `langchain-mcp-adapters` (version 0.3.2 when this was written): `MultiServerMCPClient` connects to a server and converts its **tools** into 🟦LangChain tools that a 🟦LangGraph 🟪agent can call; `get_resources` returns resources as `Blob`s; `get_prompt` returns a 🟪prompt as chat messages.

| It does | It does not |
| --- | --- |
| Connect to 🟦MCP servers (streamable HTTP, stdio and others) and discover what they offer | Build a server: `@server.tool()`, `@server.resource()` and `@server.prompt()` stay ours |
| Turn MCP tools into LangChain tools, so a LangGraph agent can use them without hand-written glue | Decide which operations are exposed, or who may call them |
| Load resources and prompts | Replace the confirmation step, the audit log or the 🟪guardrails |

The lab environment has its own pinned MCP SDK (1.30); our server runs on the 2.x SDK of the main application. They talk over the standard protocol, but the application's own environment does not install the adapters (see the ADR).

## "FastMCP" in this repository

The server class here is `MCPServer` from the official `mcp` package (2.3). In the 1.x SDK the same high-level class was called `FastMCP` (the lab's stand-in server imports it that way). A third-party package named `fastmcp` also exists and has its own OpenAPI helper; we tried it for E6.3 and chose our own small generator (ADR 0046). When someone says "🟦FastMCP", ask which one.

## Capabilities that are not built here

🟦MCP clients can also offer **sampling** (the server asks the client's model for a completion), **elicitation** (the server asks the person a question) and **roots** (the client tells the server which folders it may use). The installed SDK has the matching client callbacks (`sampling_callback`, `elicitation_callback`, `list_roots_callback`) and server calls (`create_message`, `elicit`, `list_roots`). We checked that they exist; we did **not** run them.

## What the tests prove

| File | What |
| --- | --- |
| `apps/api-py/tests/test_mcp_capabilities.py` | the real server over a real local port with the real client lists the four tools, the two resources (one template) and the two 🟪prompts; reads both resources; the audit rows; an unknown company is a clear not-found; resources contain no write; prompts return messages |
| `apps/api-py/tests/test_mcp_openapi.py` | the generated file is up to date; only allowlisted operations; only `GET`; a write, an unknown id or a duplicate name stops the generator; a new endpoint is not exposed; a call makes one `GET` with the path filled in; API errors are reported, not raised; the main server is unchanged |
| `comparisons/tests/test_mcp_client.py` | the adapters against a small stand-in server: tools, resources, prompts, and a 🟦LangGraph 🟪agent calling an 🟦MCP tool (a scripted model, no key) |

## Try it

```bash
just up                                            # the stack (or only db and qdrant plus the API)
just mcp-capabilities http://localhost:8002/mcp crm://companies
just mcp-capabilities http://localhost:8002/mcp "crm://companies/acme/summary"
just mcp-generate-check                            # the generated tools are up to date
just mcp-openapi-server                            # port 8004, needs the API on 8001 (set MCP_OPENAPI_API_URL)
just mcp-call http://localhost:8004/mcp get_company '{"company_id": 1}'
```

## Questions to check yourself

1. A person wants a "review this account" shortcut in their 🟦MCP client. Tool, resource or 🟪prompt? (A prompt.)
2. Why is the generator allowed to list only `GET` operations? (A write needs the confirmation step and the audit log; generation must not be a way around them.)
3. What does `langchain-mcp-adapters` replace on the server side? (Nothing; it is a client library.)

## Follow-up

The Java edition (🟦Spring AI) gets the same stage later: `@McpResource` and `@McpPrompt` next to `@McpTool`.
