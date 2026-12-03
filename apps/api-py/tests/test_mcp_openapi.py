"""E6: tools generated from the API's OpenAPI document, through an allowlist, reads only."""

import copy
import json

import httpx
import pytest

from app.main import app
from app.mcp import openapi_gen, openapi_server

SPEC = app.openapi()
POLICY = openapi_gen.load_policy()
DEFINITIONS = openapi_gen.load_generated()


def test_the_generated_file_is_up_to_date():
    """Fails when the API or the policy changed and `just mcp-generate` was not run (like the ai-terms check)."""
    assert openapi_gen.OUTPUT_PATH.read_text() == openapi_gen.generate()


def test_only_allowlisted_operations_become_tools():
    assert [d["name"] for d in DEFINITIONS] == [p["name"] for p in POLICY]
    in_api = sum(1 for item in SPEC["paths"].values() for _ in item)
    assert len(DEFINITIONS) < in_api  # most of the API stays invisible to the model


def test_every_generated_tool_is_a_get():
    assert {d["method"] for d in DEFINITIONS} == {"GET"}


def test_extra_description_text_is_added_after_the_apis_own():
    by_name = {d["name"]: d["description"] for d in DEFINITIONS}
    assert by_name["get_company"].endswith("not the company name.")
    assert "single company" in by_name["get_company"]


def test_generation_is_deterministic():
    assert openapi_gen.render(DEFINITIONS) == openapi_gen.render(
        openapi_gen.build_definitions(copy.deepcopy(SPEC), POLICY)
    )


def test_a_write_in_the_policy_stops_the_generator():
    policy = [{"operation_id": "confirm_api_v1_agent_confirm_post", "name": "confirm"}]
    with pytest.raises(openapi_gen.PolicyError, match="only reads can be generated"):
        openapi_gen.build_definitions(SPEC, policy)


def test_an_unknown_operation_or_a_bad_or_duplicate_name_stops_the_generator():
    with pytest.raises(openapi_gen.PolicyError, match="not in the API"):
        openapi_gen.build_definitions(SPEC, [{"operation_id": "nope", "name": "x"}])
    first = POLICY[0]
    with pytest.raises(openapi_gen.PolicyError, match="valid, unique"):
        openapi_gen.build_definitions(SPEC, [first, first])
    with pytest.raises(openapi_gen.PolicyError, match="valid, unique"):
        openapi_gen.build_definitions(SPEC, [{**first, "name": "has space"}])


def test_a_new_api_endpoint_is_not_exposed_until_it_is_listed():
    spec = copy.deepcopy(SPEC)
    spec["paths"]["/api/v1/secrets"] = {
        "get": {"operationId": "list_secrets", "summary": "Secrets", "parameters": []}
    }
    names = [d["name"] for d in openapi_gen.build_definitions(spec, POLICY)]
    assert "list_secrets" not in names and names == [p["name"] for p in POLICY]


@pytest.fixture
def audit(monkeypatch):
    seen: list[tuple] = []

    async def log(tool_name, arguments, status, summary, company_id):
        seen.append((tool_name, arguments, status))

    monkeypatch.setattr(openapi_server, "_log_tool_call", log)
    return seen


def body(result) -> dict:
    """The tool's JSON answer, from the text block MCP wraps it in."""
    return json.loads(result.content[0].text)


def mock_client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_the_server_offers_exactly_the_generated_tools_with_their_schemas():
    server = openapi_server.build_server(DEFINITIONS, "http://api.local")
    tools = {t.name: t for t in await server.list_tools()}
    assert set(tools) == {p["name"] for p in POLICY}
    schema = tools["get_company"].input_schema
    assert schema["properties"]["company_id"]["type"] == "integer"
    assert schema["required"] == ["company_id"]


@pytest.mark.asyncio
async def test_a_call_makes_one_get_with_the_path_filled_in_and_is_audited(audit):
    seen: list[httpx.Request] = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"id": 7, "name": "Acme"})

    server = openapi_server.build_server(
        DEFINITIONS, "http://api.local", client=mock_client(handler)
    )
    result = await server.call_tool("get_company", {"company_id": 7})
    assert [(r.method, r.url.path) for r in seen] == [("GET", "/api/v1/companies/7")]
    assert body(result)["body"]["name"] == "Acme"
    assert audit == [("openapi:get_company", {"company_id": 7}, "executed")]


@pytest.mark.asyncio
async def test_an_api_error_or_a_down_api_is_reported_not_raised(audit):
    def not_found(request):
        return httpx.Response(404, json={"detail": "Company not found"})

    server = openapi_server.build_server(
        DEFINITIONS, "http://api.local", client=mock_client(not_found)
    )
    result = await server.call_tool("get_company", {"company_id": 99})
    assert body(result)["status"] == "error"
    assert body(result)["httpStatus"] == 404

    def down(request):
        raise httpx.ConnectError("refused")

    server = openapi_server.build_server(DEFINITIONS, "http://api.local", client=mock_client(down))
    result = await server.call_tool("list_companies", {})
    assert body(result)["status"] == "error"
    assert [a[2] for a in audit] == ["error", "error"]


def test_the_main_server_is_unchanged_by_the_generated_one():
    from app.mcp.schemas import TOOL_ARGS
    from app.mcp.server import server

    assert set(TOOL_ARGS) == {
        "get_company_summary",
        "get_open_deals",
        "search_documents",
        "create_followup_task",
    }
    assert server.name == "customer-compass-tools"
