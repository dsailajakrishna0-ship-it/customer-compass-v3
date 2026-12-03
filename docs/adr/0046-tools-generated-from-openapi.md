# ADR 0046: MCP tools generated from the API's OpenAPI document, through an allowlist

- **Status:** Accepted
- **Date:** 2026-12-03
- **Roadmap sub-stage:** E6.3 ([stage guide](../stages/E6-mcp-capabilities.md))

## Context

Our MCP server has four hand-written tools. Writing one per API operation does not scale and drifts from the API. The API already describes itself (`app.openapi()`), so tool definitions can be generated. Two risks: a new endpoint silently becoming a model-callable tool, and a generated write bypassing the confirmation step and the audit log.

We tried the third-party `fastmcp` package (4.2.6), which can build a server from an OpenAPI document. It worked: three tools from a route map.

## Decision

1. **Our own small generator** (`app/mcp/openapi_gen.py`, about 150 lines), not the `fastmcp` package. Reasons, measured in the trial: it adds 61 packages including a second HTTP client (`httpx2`); it names tools automatically (from the operation id, which is long and ugly for the model); it selects operations by path-pattern route maps, not by a reviewed list of operation ids.
2. **An allowlist file decides** (`mcp_openapi_policy.yaml`): operation id, a model-facing name and an optional extra description. Anything not listed is invisible.
3. **Reads only.** A listed operation that is not a `GET` raises `PolicyError`. Writes stay hand-written, behind the confirmation gate and the audit log.
4. **Output is generated, never hand-edited** (`app/mcp/generated/openapi_tools.json`, sorted keys). A stale check (`just mcp-generate-check` and a test) fails when the file differs from what the generator would write now.
5. **A separate, off-by-default server** (port 8004), so the main server's four tools and `contracts/mcp-tools.json` do not change.
6. Each call makes one `GET` to the API (so the API's validation applies), caps the result at 20,000 characters, reports HTTP errors as results, and writes an `openapi:<name>` audit row.

## Consequences

- The model sees a small, reviewed part of the API. Adding a tool is a one-line policy change plus `just mcp-generate`.
- The stale check also fires when FastAPI changes how it writes the OpenAPI text or a docstring changes; the fix is to regenerate and read the diff. That is intended, but it is a maintenance cost.
- Parameter types are limited to string, integer, number and boolean in path or query; anything else stops the generator rather than guessing.
- We own the generator: if the project later needs request bodies or auth schemes, that is new work (or a reason to revisit `fastmcp`).

## How this was checked

`tests/test_mcp_openapi.py` (generated file up to date, allowlist only, GET only, a write stops the generator, a new endpoint is not exposed, a call makes one GET and is audited, errors are reported). Run live: the generated server listed its four tools and `get_company` returned real data through the real API. The `fastmcp` comparison was a short trial, not a benchmark.
