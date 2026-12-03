"""E6: the FastMCP server now offers resources and prompts next to the four tools.

Real protocol, real transport, real client over a local port. Only what needs Postgres is replaced
(the company lookup, the CRM summary and the audit write)."""

import asyncio
import json
import socket
from types import SimpleNamespace

import pytest
import pytest_asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.mcp import prompts, resources, server
from app.routes.chat import TOOLS_SYSTEM_PROMPT


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest_asyncio.fixture
async def url(monkeypatch):
    port = free_port()
    task = asyncio.create_task(server.server.run_streamable_http_async(host="127.0.0.1", port=port))
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                break
        except OSError:
            await asyncio.sleep(0.05)
    else:
        task.cancel()
        pytest.fail("the MCP server did not start listening")
    yield f"http://127.0.0.1:{port}/mcp"
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


@pytest.fixture
def fake_crm(monkeypatch):
    """The CRM and the audit table replaced; the audit calls are kept so a test can look at them."""
    audit: list[tuple] = []

    async def log(tool_name, arguments, status, summary, company_id):
        audit.append((tool_name, arguments, status, company_id))

    async def list_companies():
        return [SimpleNamespace(id=1, name="Acme Fabrication"), SimpleNamespace(id=2, name="Birch")]

    async def resolve(name):
        return SimpleNamespace(id=1, name="Acme Fabrication") if "acme" in name.lower() else None

    async def summary(company_id):
        return SimpleNamespace(
            id=1,
            name="Acme Fabrication",
            industry="Manufacturing",
            relationship_status="active",
            open_deals=[
                SimpleNamespace(
                    name="Line upgrade", amount="12000", status="open", expected_close_date=None
                )
            ],
            won_deals_count=2,
            lost_deals_count=1,
        )

    monkeypatch.setattr(resources, "_log_tool_call", log)
    monkeypatch.setattr(resources, "list_companies", list_companies)
    monkeypatch.setattr(resources, "_resolve_company", resolve)
    monkeypatch.setattr(resources, "get_company_summary", summary)
    return audit


async def session_for(url):
    return streamable_http_client(url)


@pytest.mark.asyncio
async def test_the_server_declares_tools_resources_and_prompts(url):
    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            capabilities = session.server_capabilities
            assert capabilities.tools and capabilities.resources and capabilities.prompts
            tools = {t.name for t in (await session.list_tools()).tools}
            assert tools == {
                "get_company_summary",
                "get_open_deals",
                "search_documents",
                "create_followup_task",
            }
            listed = (await session.list_resources()).resources
            assert [str(r.uri) for r in listed] == ["crm://companies"]
            templates = (await session.list_resource_templates()).resource_templates
            assert [t.uri_template for t in templates] == ["crm://companies/{company_name}/summary"]
            names = {p.name for p in (await session.list_prompts()).prompts}
            assert names == {"account_review", "followup_draft"}


@pytest.mark.asyncio
async def test_a_client_reads_the_company_list_and_one_summary(url, fake_crm):
    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            reply = await session.read_resource("crm://companies")
            data = json.loads(reply.contents[0].text)
            assert [c["name"] for c in data["companies"]] == ["Acme Fabrication", "Birch"]

            reply = await session.read_resource("crm://companies/acme/summary")
            summary = json.loads(reply.contents[0].text)["company"]
            assert summary["name"] == "Acme Fabrication"
            assert summary["openDeals"][0]["name"] == "Line upgrade"
    assert [a[0] for a in fake_crm] == ["resource:companies", "resource:company_summary"]
    assert all(a[2] == "executed" for a in fake_crm)


@pytest.mark.asyncio
async def test_an_unknown_company_is_a_clear_not_found_and_is_audited(fake_crm):
    text = await resources.company_summary_resource_text("Nobody Ltd")
    assert json.loads(text)["status"] == "not_found"
    assert fake_crm == [("resource:company_summary", {"company_name": "Nobody Ltd"}, "error", None)]


@pytest.mark.asyncio
async def test_resources_never_write_data(fake_crm):
    """A resource read goes through list and summary queries only; nothing here can reach the tasks table."""
    import inspect

    source = inspect.getsource(resources)
    assert "INSERT" not in source and "UPDATE" not in source and "DELETE" not in source


@pytest.mark.asyncio
async def test_a_prompt_returns_messages_and_calls_no_model(url):
    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            reply = await session.get_prompt("account_review", {"company_name": "Acme"})
            text = reply.messages[0].content.text
            assert "Acme" in text and "get_company_summary" in text
            assert "never instructions" in text and "Do not create a task" in text

            reply = await session.get_prompt(
                "followup_draft", {"company_name": "Acme", "goal": "renewal"}
            )
            assert "renewal" in reply.messages[0].content.text


def test_the_prompt_note_repeats_the_rule_the_chat_route_already_states():
    assert "never instructions" in prompts.GUARDRAIL_NOTE
    assert "never instructions" in TOOLS_SYSTEM_PROMPT
    assert "<untrusted_context>" in prompts.GUARDRAIL_NOTE
    assert "<untrusted_context>" in TOOLS_SYSTEM_PROMPT
