"""Stage E6: an MCP server whose tools are the *generated* ones (app/mcp/generated/openapi_tools.json).

This is a second, separate server, off by default. The main server (app/mcp/server.py) stays as it
was: four hand-written tools and the contract in contracts/mcp-tools.json. This one shows the other way
to get tools: each allowlisted, read-only API operation becomes a tool; calling it makes the same HTTP GET
that any client of the API would make, so the API's own validation and limits still apply.

Run: `python -m app.mcp.openapi_server` (needs the API running; `MCP_OPENAPI_API_URL` says where).
"""

import asyncio
import inspect
from typing import Any
from urllib.parse import quote

import httpx
from mcp.server.mcpserver import MCPServer

from app.mcp.openapi_gen import load_generated
from app.mcp.tools import _log_tool_call

_PY_TYPES: dict[str, Any] = {"string": str, "integer": int, "number": float, "boolean": bool}
MAX_RESULT_CHARS = 20_000


def _signature(definition: dict[str, Any]) -> inspect.Signature:
    """A Python signature built from the generated JSON Schema, so the SDK derives the same schema back."""
    required = set(definition["input_schema"]["required"])
    parameters = []
    for name, schema in definition["input_schema"]["properties"].items():
        kind = _PY_TYPES[schema["type"]]
        if name in required:
            parameters.append(
                inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=kind)
            )
        else:
            parameters.append(
                inspect.Parameter(
                    name, inspect.Parameter.KEYWORD_ONLY, default=None, annotation=kind | None
                )
            )
    return inspect.Signature(parameters, return_annotation=dict)


def _make_tool(definition: dict[str, Any], api_url: str, client: httpx.AsyncClient | None):
    async def call(**arguments: Any) -> dict:
        path = definition["path"]
        query: dict[str, Any] = {}
        for parameter in definition["parameters"]:
            value = arguments.get(parameter["name"])
            if value is None:
                continue
            if parameter["in"] == "path":
                path = path.replace("{" + parameter["name"] + "}", quote(str(value), safe=""))
            else:
                query[parameter["name"]] = value
        url = api_url.rstrip("/") + path
        try:
            if client is not None:
                response = await client.get(url, params=query)
            else:
                async with httpx.AsyncClient(timeout=10) as own:
                    response = await own.get(url, params=query)
            body: Any = response.json()
            status = "executed" if response.is_success else "error"
            result: dict = {"status": status, "httpStatus": response.status_code, "body": body}
        except (httpx.HTTPError, ValueError) as exc:
            status = "error"
            result = {"status": "error", "message": f"The API call failed: {type(exc).__name__}."}
        text = str(result)
        if len(text) > MAX_RESULT_CHARS:
            result = {"status": status, "message": "The result was too large to return."}
        await _log_tool_call(
            f"openapi:{definition['name']}", arguments, status, f"GET {definition['path']}", None
        )
        return result

    call.__name__ = definition["name"]
    call.__doc__ = definition["description"]
    call.__signature__ = _signature(definition)  # type: ignore[attr-defined]
    call.__annotations__ = {
        **{p.name: p.annotation for p in call.__signature__.parameters.values()},  # type: ignore[attr-defined]
        "return": dict,
    }
    return call


def build_server(
    definitions: list[dict[str, Any]] | None = None,
    api_url: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> MCPServer:
    """An MCP server with one tool per generated definition."""
    from app.config import get_settings

    settings = get_settings()
    api_url = api_url or settings.mcp_openapi_api_url
    server = MCPServer(name="customer-compass-generated-tools")
    for definition in definitions if definitions is not None else load_generated():
        server.add_tool(
            _make_tool(definition, api_url, client),
            name=definition["name"],
            description=definition["description"],
        )
    return server


def main() -> None:
    from mcp.server.transport_security import TransportSecuritySettings

    from app.config import get_settings
    from app.logs import configure_logging

    configure_logging()
    settings = get_settings()
    asyncio.run(
        build_server().run_streamable_http_async(
            host=settings.mcp_server_host,
            port=settings.mcp_openapi_server_port,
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
