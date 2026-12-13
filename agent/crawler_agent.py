"""Agente Strands do lab 01: pesquisa na web com o AgentCore Browser.

O mesmo código roda em dois lugares:
  - local, para testar:            python -m agent.crawler_agent "sua pergunta"
  - no AgentCore Runtime (fase 3): agent/app.py importa build_agent()

Ferramentas do agente:
  - fetch_page / crawl_site: o crawler deste lab (crawler/core.py), que abre uma
    sessão no AgentCore Browser. O navegador sempre roda na AWS.
  - aws_kb_*: AWS Knowledge MCP Server (remoto, oficial, sem autenticação), para
    consultar documentação, What's New e disponibilidade regional da AWS.
"""

from __future__ import annotations

import os
import sys
from dataclasses import asdict

from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

from crawler.core import CrawlConfig, crawl, fetch_one, save_results

MODEL_ID = os.getenv("MODEL_ID", "us.amazon.nova-2-lite-v1:0")  # Amazon Nova 2 Lite
PRICE_IN = float(os.getenv("MODEL_PRICE_IN", "0.33"))    # US$ por 1M tokens de entrada
PRICE_OUT = float(os.getenv("MODEL_PRICE_OUT", "2.75"))  # US$ por 1M tokens de saída
AWS_KNOWLEDGE_MCP_URL = os.getenv("AWS_KNOWLEDGE_MCP_URL", "https://knowledge-mcp.global.api.aws")

# Limites do lab para não gerar custo inesperado
MAX_PAGES_LIMIT = int(os.getenv("MAX_PAGES_LIMIT", "10"))
MAX_DEPTH_LIMIT = int(os.getenv("MAX_DEPTH_LIMIT", "2"))

SYSTEM_PROMPT = """Você é um assistente de pesquisa técnica que navega na web.
- Para ler uma URL use fetch_page. Para várias páginas do mesmo site use crawl_site (no máximo 5 páginas).
- Para dúvidas sobre serviços AWS consulte as ferramentas aws_kb_* (documentação oficial).
- Responda em português, de forma objetiva, e liste as URLs que você usou como fontes.
"""


@tool
async def fetch_page(url: str, max_chars: int = 8000) -> dict:
    """Abre uma URL no AgentCore Browser e devolve título, status HTTP, texto visível e links.

    Args:
        url: endereço completo (https://...)
        max_chars: máximo de caracteres de texto devolvidos (500 a 20000)
    """
    r = await fetch_one(url, max_text_chars=max(500, min(max_chars, 20_000)))
    d = asdict(r)
    d["links"] = d["links"][:50]
    return d


@tool
async def crawl_site(start_url: str, max_pages: int = 5, max_depth: int = 1) -> dict:
    """Faz crawl em largura a partir de start_url, no mesmo domínio, respeitando robots.txt.

    Salva o resultado completo em JSONL (S3 se OUTPUT_BUCKET estiver definido) e devolve
    um resumo com título e trecho de cada página.

    Args:
        start_url: página inicial
        max_pages: número máximo de páginas
        max_depth: profundidade máxima de links a seguir
    """
    cfg = CrawlConfig(start_url=start_url,
                      max_pages=max(1, min(max_pages, MAX_PAGES_LIMIT)),
                      max_depth=max(0, min(max_depth, MAX_DEPTH_LIMIT)))
    results = await crawl(cfg)
    bucket = os.getenv("OUTPUT_BUCKET") or None
    saved = save_results(results, start_url, out_dir="/tmp/output", bucket=bucket)
    return {
        "saved_to": saved,
        "pages": len(results),
        "summary": [{"url": r.url, "status": r.status, "title": r.title,
                     "snippet": r.text[:1500], "error": r.error} for r in results],
    }


def build_agent() -> Agent:
    """Cria o agente com o modelo do Bedrock, o crawler e o AWS Knowledge MCP."""
    aws_kb = MCPClient(url=AWS_KNOWLEDGE_MCP_URL, prefix="aws_kb", continue_on_error=True)
    model = BedrockModel(model_id=MODEL_ID, region_name=os.getenv("AWS_REGION", "us-east-1"),
                         temperature=0.2, max_tokens=4000)
    return Agent(model=model, tools=[fetch_page, crawl_site, aws_kb],
                 system_prompt=SYSTEM_PROMPT, callback_handler=None)


def usage_report(result) -> dict:
    """Tokens e custo estimado do modelo para uma resposta do agente."""
    u = result.metrics.accumulated_usage
    tin, tout = u.get("inputTokens", 0), u.get("outputTokens", 0)
    return {"model": MODEL_ID, "input_tokens": tin, "output_tokens": tout,
            "cycles": result.metrics.cycle_count,
            "model_cost_usd": round(tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT, 6)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Uso: python -m agent.crawler_agent "sua pergunta"')
    res = build_agent()(" ".join(sys.argv[1:]))
    print(str(res))
    print("\n---\n", usage_report(res))
