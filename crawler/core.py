"""Crawler que usa o Amazon Bedrock AgentCore Browser como navegador remoto.

O navegador roda isolado na AWS. Aqui só conectamos via CDP (Chrome DevTools
Protocol) com o Playwright e mandamos navegar, ler o texto e coletar links.
Nenhum Chromium local é necessário.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
import urllib.robotparser
from collections import deque
from dataclasses import asdict, dataclass, field
from urllib.parse import urldefrag, urljoin, urlparse

from bedrock_agentcore.tools.browser_client import BrowserClient
from playwright.async_api import async_playwright

USER_AGENT_HINT = "AgentCoreCrawlerLab"
DEFAULT_BROWSER_ID = "aws.browser.v1"  # navegador gerenciado pela AWS


@dataclass
class PageResult:
    url: str
    depth: int
    status: int | None = None
    title: str = ""
    text: str = ""
    links: list[str] = field(default_factory=list)
    error: str | None = None
    elapsed_ms: int = 0


@dataclass
class CrawlConfig:
    start_url: str
    max_pages: int = 10
    max_depth: int = 1
    same_domain: bool = True
    respect_robots: bool = True
    delay_seconds: float = 1.0
    max_text_chars: int = 20_000
    nav_timeout_ms: int = 30_000
    region: str = field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    browser_id: str = field(default_factory=lambda: os.getenv("BROWSER_ID", DEFAULT_BROWSER_ID))
    session_timeout_seconds: int = 900


def _normalize(url: str) -> str:
    url, _ = urldefrag(url)
    return url.rstrip("/") or url


def _robots_for(start_url: str) -> urllib.robotparser.RobotFileParser | None:
    parsed = urlparse(start_url)
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
    try:
        rp.read()
        return rp
    except Exception:
        return None  # sem robots.txt acessível: segue em frente


async def _extract(page, max_chars: int) -> tuple[str, str, list[str]]:
    title = await page.title()
    text = await page.evaluate("() => document.body ? document.body.innerText : ''")
    links = await page.eval_on_selector_all(
        "a[href]", "els => els.map(e => e.href).filter(h => h.startsWith('http'))"
    )
    return title, (text or "")[:max_chars], links


async def crawl(cfg: CrawlConfig, on_page=None) -> list[PageResult]:
    """Crawl BFS a partir de cfg.start_url usando UMA sessão do AgentCore Browser."""
    start = _normalize(cfg.start_url)
    domain = urlparse(start).netloc
    robots = _robots_for(start) if cfg.respect_robots else None

    queue: deque[tuple[str, int]] = deque([(start, 0)])
    seen = {start}
    results: list[PageResult] = []

    client = BrowserClient(cfg.region)
    client.start(identifier=cfg.browser_id, name=f"crawl-{int(time.time())}",
                 session_timeout_seconds=cfg.session_timeout_seconds)
    try:
        ws_url, headers = client.generate_ws_headers()
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(ws_url, headers=headers)
            try:
                context = browser.contexts[0] if browser.contexts else await browser.new_context()
                page = context.pages[0] if context.pages else await context.new_page()

                while queue and len(results) < cfg.max_pages:
                    url, depth = queue.popleft()
                    if robots and not robots.can_fetch(USER_AGENT_HINT, url):
                        results.append(PageResult(url=url, depth=depth, error="bloqueado por robots.txt"))
                        continue

                    t0 = time.monotonic()
                    res = PageResult(url=url, depth=depth)
                    try:
                        resp = await page.goto(url, wait_until="domcontentloaded", timeout=cfg.nav_timeout_ms)
                        res.status = resp.status if resp else None
                        res.title, res.text, links = await _extract(page, cfg.max_text_chars)
                        clean = []
                        for href in links:
                            n = _normalize(urljoin(url, href))
                            if cfg.same_domain and urlparse(n).netloc != domain:
                                continue
                            clean.append(n)
                        res.links = sorted(set(clean))
                        if depth < cfg.max_depth:
                            for n in res.links:
                                if n not in seen:
                                    seen.add(n)
                                    queue.append((n, depth + 1))
                    except Exception as exc:  # noqa: BLE001
                        res.error = f"{type(exc).__name__}: {exc}"
                    res.elapsed_ms = int((time.monotonic() - t0) * 1000)
                    results.append(res)
                    if on_page:
                        on_page(res)
                    await asyncio.sleep(cfg.delay_seconds)
            finally:
                await browser.close()
    finally:
        client.stop()  # encerra a sessão: para de cobrar na hora
    return results


async def fetch_one(url: str, region: str | None = None, browser_id: str | None = None,
                    max_text_chars: int = 20_000) -> PageResult:
    cfg = CrawlConfig(start_url=url, max_pages=1, max_depth=0, respect_robots=False,
                      delay_seconds=0, max_text_chars=max_text_chars)
    if region:
        cfg.region = region
    if browser_id:
        cfg.browser_id = browser_id
    return (await crawl(cfg))[0]


def to_jsonl(results: list[PageResult]) -> str:
    return "\n".join(json.dumps(asdict(r), ensure_ascii=False) for r in results) + "\n"


def save_results(results: list[PageResult], start_url: str, out_dir: str = "output",
                 bucket: str | None = None, prefix: str = "crawls") -> str:
    """Salva em JSONL local ou no S3 (se bucket for informado). Retorna o destino."""
    host = urlparse(start_url).netloc.replace(":", "_")
    key = f"{prefix}/{host}/{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.jsonl"
    body = to_jsonl(results)
    if bucket:
        import boto3
        boto3.client("s3").put_object(Bucket=bucket, Key=key, Body=body.encode(),
                                      ContentType="application/x-ndjson")
        return f"s3://{bucket}/{key}"
    path = os.path.join(out_dir, key)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    return path
