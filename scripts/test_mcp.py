"""
直接调用 MCP Server 中的函数进行测试（不走 MCP 协议）。
运行方式：python scripts/test_mcp.py
"""

import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rich.console import Console
from rich.rule import Rule
from rich.panel import Panel

from src.mcp.rss_server import fetch_rss, scrape_url, ingest_to_knowledge_base
from src.rag.embedder import KnowledgeBase

console = Console()

# ── 测试用的 RSS 源（按顺序备用）──────────────────────────────────────────────
RSS_CANDIDATES = [
    ("阮一峰博客",   "https://www.ruanyifeng.com/blog/atom.xml"),
    ("V2EX 最热",   "https://www.v2ex.com/index.xml"),
    ("InfoQ 中文",  "https://www.infoq.cn/feed"),
    ("SegmentFault", "https://segmentfault.com/feeds"),
]

# 用于 scrape_url 测试的简单页面（纯文本/轻量页面）
SCRAPE_URL = "https://www.v2ex.com/"


def test_fetch_rss() -> dict | None:
    """测试 RSS 抓取，找到第一个能成功的源。"""
    console.print(Rule("[bold cyan]Test 1 · fetch_rss[/bold cyan]"))

    for name, url in RSS_CANDIDATES:
        console.print(f"\n[dim]尝试: {name}[/dim]  {url}")
        raw = fetch_rss(url, max_items=5)
        data = json.loads(raw)

        if "error" in data:
            console.print(f"  [red]✗[/red] {data['error']}")
            continue

        articles = data.get("articles", [])
        console.print(
            f"  [green]✓[/green] Feed: [bold]{data.get('feed_title')}[/bold]  "
            f"获取 {data['count']} 篇"
        )
        for i, a in enumerate(articles, 1):
            console.print(f"    [{i}] {a['title']}")
        return articles[0] if articles else None

    console.print("[red]所有 RSS 源均失败，跳过后续依赖测试。[/red]")
    return None


def test_scrape_url():
    """测试网页抓取。"""
    console.print(Rule("[bold cyan]Test 2 · scrape_url[/bold cyan]"))
    console.print(f"\n[dim]抓取:[/dim] {SCRAPE_URL}")

    text = scrape_url(SCRAPE_URL)

    if text.startswith("[错误]"):
        console.print(f"  [red]✗[/red] {text}")
        return

    preview = text[:200].replace("\n", " ")
    console.print(f"  [green]✓[/green] 获取 {len(text)} 字符")
    console.print(Panel(preview + "…", title="前 200 字", border_style="dim"))


def test_ingest(article: dict | None):
    """测试入库：先记录当前数量，入库后对比。"""
    console.print(Rule("[bold cyan]Test 3 · ingest_to_knowledge_base[/bold cyan]"))

    kb = KnowledgeBase()
    before = kb.get_stats()["total_documents"]
    console.print(f"\n  入库前 KB 总量: [bold]{before}[/bold] 块")

    if article:
        title = article["title"]
        content = article["summary"] or article["title"]
        source = article["link"]
    else:
        # RSS 全部失败时用固定内容兜底
        title = "测试文章：MCP Server 验证"
        content = "这是一篇用于验证 ingest_to_knowledge_base 功能的测试文章。" * 10
        source = "https://example.com/test"

    console.print(f"  入库文章: [bold]{title[:50]}[/bold]")
    raw = ingest_to_knowledge_base(title=title, content=content, source=source)
    result = json.loads(raw)

    if result.get("status") == "ok":
        after = result["kb_total"]
        console.print(
            f"  [green]✓[/green] 写入 [bold]{result['chunks_added']}[/bold] 块  "
            f"KB 总量: {before} → [bold]{after}[/bold]"
        )
    else:
        console.print(f"  [red]✗[/red] {result}")


def main():
    console.print(Panel.fit(
        "[bold cyan]MCP Server 功能测试[/bold cyan]\n"
        "直接调用函数，不经过 MCP 协议",
        border_style="cyan",
    ))

    first_article = test_fetch_rss()
    test_scrape_url()
    test_ingest(first_article)

    console.print(Rule("[bold green]测试完成[/bold green]"))


if __name__ == "__main__":
    main()
