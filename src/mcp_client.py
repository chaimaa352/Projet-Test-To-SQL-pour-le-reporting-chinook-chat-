"""Synchronous Python client for the local Text-to-SQL MCP server."""
import asyncio
from pathlib import Path
import sys
from typing import Any

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.types import TextContent

PROJECT_ROOT = Path(__file__).resolve().parents[1]


async def _call_tool(tool_name: str, arguments: dict[str, Any]) -> Any:
    server = StdioServerParameters(
        command=sys.executable,
        args=['-m', 'src.mcp_server'],
        cwd=PROJECT_ROOT,
    )
    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            if result.isError:
                details = '\n'.join(
                    item.text for item in result.content if isinstance(item, TextContent)
                )
                raise RuntimeError(f'Erreur de l’outil MCP {tool_name}: {details}')
            structured = result.structuredContent
            if structured is not None and 'result' in structured:
                return structured['result']
            return [item.text for item in result.content if isinstance(item, TextContent)]


def call_tool(tool_name: str, arguments: dict[str, Any]) -> Any:
    """Starts the local Python MCP server and invokes one tool over stdio."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_call_tool(tool_name, arguments))
    raise RuntimeError(
        'Le client MCP synchrone ne peut pas être appelé depuis une boucle asyncio active.'
    )
