"""
CollectorAgent — 不调用 Claude API，纯 Python 批量采集脚本。
流程：RSS 获取文章列表 → 逐篇抓取全文 → 入库 ChromaDB
"""

import json
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn

from src.agent import AgentMessage
from src.rag.embedder import KnowledgeBase
from src.mcp.rss_server import fetch_rss, scrape_url, ingest_to_knowledge_base

console = Console()

# 全文至少要有这么多字符才算有效内容（过滤 JS 空壳 / 纯跳转页）
_MIN_CONTENT_CHARS = 100

# 判断抓到的内容是否为有效正文（而非 JS 壳）
_JS_SIGNALS = ("window.dataLayer", "document.write", "var _hmt", "gtag(", "dataLayer.push")


def _is_valid_content(text: str) -> bool:
    if len(text) < _MIN_CONTENT_CHARS:
        return False
    # 如果开头几百字充斥 JS 特征，判定为空壳
    head = text[:500]
    return not any(sig in head for sig in _JS_SIGNALS)


class CollectorAgent:
    def __init__(self, rss_urls: list[str]):
        self.rss_urls = rss_urls
        self.kb = KnowledgeBase()

    def collect(self) -> AgentMessage:
        """遍历所有 RSS 源，采集文章并入库，返回统计 AgentMessage。"""
        before = self.kb.get_stats()["total_documents"]

        all_articles: list[dict] = []   # {title, link, summary, source_url}
        sources: list[str] = []

        # ── Step 1：从所有 RSS 源获取文章列表 ────────────────────
        console.print(f"\n[bold cyan]Collector[/bold cyan] 开始采集，共 {len(self.rss_urls)} 个 RSS 源")
        for rss_url in self.rss_urls:
            console.print(f"  [dim]RSS →[/dim] {rss_url}")
            raw = fetch_rss(rss_url, max_items=10)
            data = json.loads(raw)

            if "error" in data:
                console.print(f"  [red]✗ 跳过：{data['error']}[/red]")
                continue

            articles = data.get("articles", [])
            console.print(f"  [green]✓[/green] 获取 {len(articles)} 篇  ({data.get('feed_title', '')})")

            for a in articles:
                all_articles.append({
                    "title":      a["title"],
                    "link":       a["link"],
                    "summary":    a.get("summary", ""),
                    "source_url": rss_url,
                })

            # 记录域名作为 source 标识
            try:
                from urllib.parse import urlparse
                domain = urlparse(rss_url).netloc
                if domain and domain not in sources:
                    sources.append(domain)
            except Exception:
                pass

        if not all_articles:
            return AgentMessage(
                sender="collector",
                status="error",
                error_msg="所有 RSS 源均无法获取文章",
                content={"articles_fetched": 0, "articles_ingested": 0,
                         "sources": sources, "article_titles": []},
            )

        # ── Step 2：逐篇抓取全文并入库 ───────────────────────────
        total = len(all_articles)
        ingested_titles: list[str] = []
        failed = 0

        console.print(f"\n[bold cyan]Collector[/bold cyan] 开始入库，共 {total} 篇文章\n")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            console=console,
            transient=False,
        ) as progress:
            task = progress.add_task("抓取 & 入库", total=total)

            for idx, article in enumerate(all_articles, 1):
                title   = article["title"] or f"无标题文章 #{idx}"
                link    = article["link"]
                summary = article["summary"]

                progress.update(task, description=f"[{idx}/{total}] {title[:30]}…")

                # 尝试抓取全文
                content = ""
                if link:
                    try:
                        scraped = scrape_url(link)
                        if _is_valid_content(scraped):
                            content = scraped
                        else:
                            console.print(
                                f"  [yellow]~[/yellow] [{idx}] 全文为 JS 空壳，降级用摘要 — {title[:40]}"
                            )
                    except Exception as e:
                        console.print(f"  [red]✗[/red] [{idx}] 抓取异常: {e}")

                # 降级：用 RSS summary
                if not content:
                    if summary:
                        content = summary
                    else:
                        console.print(f"  [dim]–[/dim] [{idx}] 无内容可入库，跳过")
                        failed += 1
                        progress.advance(task)
                        continue

                # 入库
                try:
                    raw_result = ingest_to_knowledge_base(
                        title=title, content=content, source=link or article["source_url"]
                    )
                    result = json.loads(raw_result)
                    if result.get("status") == "ok":
                        ingested_titles.append(title)
                        console.print(
                            f"  [green]✓[/green] [{idx}] 入库 {result['chunks_added']} 块 — {title[:40]}"
                        )
                    else:
                        console.print(f"  [red]✗[/red] [{idx}] 入库失败: {result}")
                        failed += 1
                except Exception as e:
                    console.print(f"  [red]✗[/red] [{idx}] 入库异常: {e}")
                    failed += 1

                progress.advance(task)

        after = self.kb.get_stats()["total_documents"]
        console.print(
            f"\n[bold green]Collector 完成[/bold green]  "
            f"入库 {len(ingested_titles)}/{total} 篇  "
            f"KB: {before} → {after} 块"
        )

        return AgentMessage(
            sender="collector",
            status="success",
            content={
                "articles_fetched":  total,
                "articles_ingested": len(ingested_titles),
                "sources":           sources,
                "article_titles":    ingested_titles,
            },
        )
