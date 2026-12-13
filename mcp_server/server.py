"""Fase 2/3: servidor MCP que expõe o crawler como ferramentas.

- Local com Claude Code / Kiro / Cursor (stdio):  python mcp_server/server.py --stdio
- Local via HTTP (igual ao AgentCore):           python mcp_server/server.py
- No AgentCore Runtime: o container roda o modo HTTP em 0.0.0.0:8000/mcp
"""

import os
import sys
from dataclasses import asdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from mcp.server import MCPServer  # noqa: E402
from starlette.requests import Request  # noqa: E402
from starlette.responses import JSONResponse  # noqa: E402

from crawler.core import CrawlConfig, crawl, fetch_one, save_results  # noqa: E402

# Limites do lab para não gerar custo inesperado
MAX_PAGES_LIMIT = int(os.getenv("MAX_PAGES_LIMIT", "25"))
MAX_DEPTH_LIMIT = int(os.getenv("MAX_DEPTH_LIMIT", "2"))
BUCKET = os.getenv("OUTPUT_BUCKET") or None

mcp = MCPServer(
    name="agentcore-browser-crawler",
    instructions=(
        "Ferramentas para ler páginas e fazer crawl de sites usando um navegador "
        "isolado do Amazon Bedrock AgentCore Browser. Use fetch_page para uma URL e "
        "crawl_site para várias páginas do mesmo site."
    ),
)


@mcp.tool()
async def fetch_page(url: str, max_chars: int = 8000) -> dict:
    """Abre uma URL no AgentCore Browser e devolve título, status HTTP, texto visível e links."""
    r = await fetch_one(url, max_text_chars=max(500, min(max_chars, 50_000)))
    return asdict(r)


@mcp.tool()
async def crawl_site(start_url: str, max_pages: int = 10, max_depth: int = 1,
                     same_domain: bool = True) -> dict:
    """Faz crawl em largura a partir de start_url (respeita robots.txt).

    Salva o resultado completo em JSONL (S3 se OUTPUT_BUCKET estiver definido) e
    devolve um resumo com título e trecho de cada página.
    """
    cfg = CrawlConfig(start_url=start_url,
                      max_pages=max(1, min(max_pages, MAX_PAGES_LIMIT)),
                      max_depth=max(0, min(max_depth, MAX_DEPTH_LIMIT)),
                      same_domain=same_domain)
    results = await crawl(cfg)
    location = save_results(results, start_url, out_dir="/tmp/output" if BUCKET is None else "output",
                            bucket=BUCKET)
    return {
        "saved_to": location,
        "pages": len(results),
        "errors": sum(1 for r in results if r.error),
        "summary": [
            {"url": r.url, "depth": r.depth, "status": r.status, "title": r.title,
             "snippet": r.text[:300], "error": r.error}
            for r in results
        ],
    }


@mcp.custom_route("/ping", methods=["GET"])
async def ping(request: Request) -> JSONResponse:
    return JSONResponse({"status": "Healthy"})


if __name__ == "__main__":
    if "--stdio" in sys.argv:
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="streamable-http", host="0.0.0.0", port=8000, stateless_http=True)
