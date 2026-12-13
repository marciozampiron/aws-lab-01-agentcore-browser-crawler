"""Lista as ferramentas e chama fetch_page no servidor MCP local (http://localhost:8000/mcp)."""
import asyncio
import sys

from mcp import Client


async def main(url: str) -> None:
    async with Client("http://localhost:8000/mcp") as client:
        tools = await client.list_tools()
        print("Ferramentas:", [t.name for t in tools.tools])
        result = await client.call_tool("fetch_page", {"url": url, "max_chars": 500})
        print(result)


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html"))
