"""Chama o servidor MCP publicado no AgentCore Runtime (autenticação Cognito/JWT).

Precisa de: AGENT_ARN, BEARER_TOKEN, AWS_REGION  (o scripts/get_token.sh exporta)
Uso: python client/test_remote.py https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html
"""
import asyncio
import os
import sys
from urllib.parse import quote

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


async def main(url: str) -> None:
    arn, token = os.environ["AGENT_ARN"], os.environ["BEARER_TOKEN"]
    region = os.environ.get("AWS_REGION", arn.split(":")[3])
    mcp_url = (f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/"
               f"{quote(arn, safe='')}/invocations?qualifier=DEFAULT")
    print("Endpoint:", mcp_url)
    http = httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"},
                             timeout=httpx2.Timeout(30, read=300))
    async with http:
        async with Client(streamable_http_client(mcp_url, http_client=http,
                                                 terminate_on_close=False)) as client:
            tools = await client.list_tools()
            print("Ferramentas:", [t.name for t in tools.tools])
            result = await client.call_tool("crawl_site", {"start_url": url, "max_pages": 3})
            print(result)


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "https://zampaitech.blogspot.com/2026/12/golden-path-no-laptop-backstage-jenkins.html"))
