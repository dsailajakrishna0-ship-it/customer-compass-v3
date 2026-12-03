"""MCP from the client side with LangChain's MCP adapters and a LangGraph agent (E6).

`langchain-mcp-adapters` is an MCP **client** library. It connects to a server somebody else wrote (ours
is `apps/api-py/app/mcp/server.py`) and turns what the server offers into LangChain objects:

    tools      -> LangChain tools   (`get_tools`)      a LangGraph agent can call them
    resources  -> LangChain Blobs   (`get_resources`)  data the application attaches itself
    prompts    -> chat messages     (`get_prompt`)     a template the person picked, filled in

It does **not** build a server: nothing here replaces `@server.tool()`, `@server.resource()` or
`@server.prompt()`. What it saves is the glue on the client: the session, the discovery and the
conversion of each MCP tool into a tool the agent loop understands. Decisions: docs/adr/0047.
"""

from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_mcp_adapters.client import MultiServerMCPClient

SERVER = "crm"


def connect(url: str) -> MultiServerMCPClient:
    """One named MCP server over streamable HTTP, e.g. http://localhost:8002/mcp."""
    return MultiServerMCPClient({SERVER: {"transport": "streamable_http", "url": url}})


async def load_tools(client: MultiServerMCPClient) -> list[Any]:
    """The server's tools as LangChain tools (each call opens a short MCP session)."""
    return await client.get_tools(server_name=SERVER)


async def read_resources(client: MultiServerMCPClient, *uris: str) -> list[Any]:
    """The named resources as Blobs; the application decides to attach them, the model does not."""
    return await client.get_resources(SERVER, uris=list(uris))


async def fill_prompt(client: MultiServerMCPClient, name: str, **arguments: Any) -> list[Any]:
    """A server prompt filled in, as chat messages."""
    return await client.get_prompt(SERVER, name, arguments=arguments)


def build_agent(model: BaseChatModel, tools: list[Any]) -> Any:
    """A LangGraph agent (LangChain's `create_agent` runs on LangGraph) over the MCP tools."""
    return create_agent(model=model, tools=tools)
