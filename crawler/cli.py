"""Fase 1: rodar o crawler direto do seu terminal.

Exemplo:
  python -m crawler.cli https://docs.aws.amazon.com/bedrock-agentcore/ --max-pages 5 --max-depth 1
"""

import argparse
import asyncio
import os

from .core import CrawlConfig, crawl, save_results


def main() -> None:
    p = argparse.ArgumentParser(description="Crawler com AgentCore Browser")
    p.add_argument("url")
    p.add_argument("--max-pages", type=int, default=10)
    p.add_argument("--max-depth", type=int, default=1)
    p.add_argument("--all-domains", action="store_true", help="segue links para outros domínios")
    p.add_argument("--ignore-robots", action="store_true")
    p.add_argument("--delay", type=float, default=1.0)
    p.add_argument("--region", default=os.getenv("AWS_REGION", "us-east-1"))
    p.add_argument("--browser-id", default=os.getenv("BROWSER_ID", "aws.browser.v1"),
                   help="aws.browser.v1 (gerenciado) ou o id do browser customizado (com gravação)")
    p.add_argument("--bucket", default=os.getenv("OUTPUT_BUCKET"), help="salva no S3 em vez de ./output")
    a = p.parse_args()

    cfg = CrawlConfig(start_url=a.url, max_pages=a.max_pages, max_depth=a.max_depth,
                      same_domain=not a.all_domains, respect_robots=not a.ignore_robots,
                      delay_seconds=a.delay, region=a.region, browser_id=a.browser_id)

    def show(r):
        status = r.error or r.status
        print(f"[d={r.depth}] {status} {r.url}  '{r.title[:60]}'  {len(r.links)} links  {r.elapsed_ms}ms")

    results = asyncio.run(crawl(cfg, on_page=show))
    dest = save_results(results, a.url, bucket=a.bucket)
    print(f"\n{len(results)} páginas salvas em {dest}")


if __name__ == "__main__":
    main()
