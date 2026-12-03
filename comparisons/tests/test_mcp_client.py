"""E6: the MCP adapters against a small stand-in MCP server on a local port (no key, no network).

The stand-in has the same *shape* as the application's server (a tool, a resource, a template resource
and a prompt); the application's own server needs its database, and runs on a different version of the
MCP SDK, so it is checked separately (docs/stages/E6-mcp-capabilities.md). A scripted model plays the
agent's model."""

import asyncio
import socket
from contextlib import asynccontextmanager

import pytest
from lab_common.testing import ai, scripted, tool_call
from langchain_core.messages import HumanMessage, ToolMessage
from mcp.server.fastmcp import FastMCP
from mcp_tools_with_langgraph import build_agent, connect, fill_prompt, load_tools, read_resources


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@asynccontextmanager
async def stand_in_server():
    port = free_port()
    stand_in = FastMCP("stand-in", host="127.0.0.1", port=port)

    @stand_in.tool()
    def get_open_deals(company_name: str) -> str:
        """Open deals for a company."""
        return f"{company_name}: Renewal 48000"

    @stand_in.resource("crm://companies")
    def companies() -> str:
        return '["Acme Fabrication", "Bo Inc"]'

    @stand_in.resource("crm://companies/{company_name}/summary")
    def summary(company_name: str) -> str:
        return f"summary of {company_name}"

    @stand_in.prompt()
    def account_review(company_name: str) -> str:
        return f"Review {company_name}"

    task = asyncio.create_task(stand_in.run_streamable_http_async())
    try:
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                    break
            except OSError:
                await asyncio.sleep(0.05)
        else:
            pytest.fail("the stand-in MCP server did not start")
        yield f"http://127.0.0.1:{port}/mcp"
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def test_the_servers_tools_become_langchain_tools():
    async def run():
        async with stand_in_server() as url:
            return await load_tools(connect(url))

    tools = asyncio.run(run())
    assert [t.name for t in tools] == ["get_open_deals"]
    assert "company_name" in tools[0].args


def test_resources_come_back_as_blobs_and_prompts_as_messages():
    async def run():
        async with stand_in_server() as url:
            client = connect(url)
            blobs = await read_resources(client, "crm://companies", "crm://companies/Acme/summary")
            messages = await fill_prompt(client, "account_review", company_name="Acme")
            return blobs, messages

    blobs, messages = asyncio.run(run())
    assert [b.as_string() for b in blobs] == ['["Acme Fabrication", "Bo Inc"]', "summary of Acme"]
    assert [m.content for m in messages] == ["Review Acme"]


def test_a_langgraph_agent_calls_an_mcp_tool_through_the_adapter():
    model = scripted(
        ai("", [tool_call("get_open_deals", {"company_name": "Acme"})]),
        ai("Acme has one open deal."),
    )

    async def run():
        async with stand_in_server() as url:
            agent = build_agent(model, await load_tools(connect(url)))
            return await agent.ainvoke({"messages": [HumanMessage("What deals does Acme have?")]})

    result = asyncio.run(run())
    tool_messages = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1
    assert "Acme: Renewal 48000" in str(tool_messages[0].content)
    assert result["messages"][-1].content == "Acme has one open deal."
    assert model.tools_bound == ["get_open_deals"]
