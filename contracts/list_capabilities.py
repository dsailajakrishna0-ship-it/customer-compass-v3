#!/usr/bin/env python3
"""Shows everything an MCP server offers, with the official client: tools, resources and prompts.

    uv run --project apps/api-py python contracts/list_capabilities.py http://localhost:8002/mcp
    uv run --project apps/api-py python contracts/list_capabilities.py http://localhost:8002/mcp crm://companies
    uv run --project apps/api-py python contracts/list_capabilities.py http://localhost:8002/mcp \\
        crm://companies/Acme/summary

With a resource URI as the second argument it also reads that resource. It reads and lists only: no tool
is called, so nothing is written. For a prompt, add `--prompt NAME key=value ...` to fetch its messages.
"""

from __future__ import annotations

import asyncio
import json
import sys


async def run(url: str, read_uri: str | None, prompt: tuple[str, dict[str, str]] | None) -> int:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            capabilities = session.server_capabilities
            offered = sorted(
                name
                for name in ("tools", "resources", "prompts")
                if getattr(capabilities, name, None)
            )
            print(f"The server declares: {', '.join(offered) or 'nothing'}")

            print("\nTOOLS (the model calls these)")
            for tool in (await session.list_tools()).tools:
                print(f"  {tool.name}: {json.dumps(tool.input_schema.get('properties', {}))}")

            print("\nRESOURCES (the client reads these)")
            for resource in (await session.list_resources()).resources:
                print(f"  {resource.uri}  ({resource.name})")
            for template in (await session.list_resource_templates()).resource_templates:
                print(f"  {template.uri_template}  ({template.name}, a template)")

            print("\nPROMPTS (the person picks these)")
            for item in (await session.list_prompts()).prompts:
                arguments = ", ".join(a.name for a in item.arguments or [])
                print(f"  {item.name}({arguments})")

            if read_uri:
                print(f"\nREAD {read_uri}")
                for content in (await session.read_resource(read_uri)).contents:
                    print(getattr(content, "text", "(binary)"))
            if prompt:
                print(f"\nPROMPT {prompt[0]}")
                reply = await session.get_prompt(prompt[0], prompt[1])
                for message in reply.messages:
                    print(f"[{message.role}] {getattr(message.content, 'text', message.content)}")
    return 0


def main(argv: list[str]) -> int:
    args = argv[1:]
    if not args:
        print(__doc__)
        return 2
    prompt = None
    if "--prompt" in args:
        at = args.index("--prompt")
        pairs = dict(item.split("=", 1) for item in args[at + 2 :])
        prompt = (args[at + 1], pairs)
        args = args[:at]
    return asyncio.run(run(args[0], args[1] if len(args) > 1 else None, prompt))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
