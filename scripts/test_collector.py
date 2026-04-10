"""
测试 CollectorAgent：采集少数派 RSS，确认 ChromaDB 文档数量增加。
运行：python scripts/test_collector.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rich.console import Console
from rich.rule import Rule
from rich.panel import Panel
from rich.table import Table
from rich import box

from src.agent.collector_agent import CollectorAgent
from src.rag.embedder import KnowledgeBase

console = Console()

RSS_URLS = [
    "https://www.ruanyifeng.com/blog/atom.xml",   # 阮一峰博客
    "https://www.v2ex.com/index.xml",              # V2EX 热门
]


def main():
    console.print(Panel.fit(
        "[bold cyan]CollectorAgent 测试[/bold cyan]\n"
        f"RSS 源：{', '.join(RSS_URLS)}",
        border_style="cyan",
    ))

    # 采集前的基线
    kb = KnowledgeBase()
    before = kb.get_stats()["total_documents"]
    console.print(f"\n采集前 KB 总量：[bold]{before}[/bold] 块")

    # 运行 Collector
    console.print(Rule())
    agent = CollectorAgent(rss_urls=RSS_URLS)
    msg = agent.collect()
    console.print(Rule())

    # 打印 AgentMessage
    console.print(f"\n[bold]AgentMessage[/bold]")
    console.print(f"  sender    : {msg.sender}")
    console.print(f"  status    : [{'green' if msg.status == 'success' else 'red'}]{msg.status}[/]")
    console.print(f"  timestamp : {msg.timestamp}")

    c = msg.content
    console.print(f"  articles_fetched  : {c['articles_fetched']}")
    console.print(f"  articles_ingested : {c['articles_ingested']}")
    console.print(f"  sources           : {c['sources']}")

    # 入库文章列表
    if c["article_titles"]:
        table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
        table.add_column("#", justify="right", style="dim", width=3)
        table.add_column("入库文章标题")
        for i, title in enumerate(c["article_titles"], 1):
            table.add_row(str(i), title)
        console.print(table)

    # 验证数量变化
    after = kb.get_stats()["total_documents"]
    delta = after - before
    status = "[green]✓ 增加[/green]" if delta > 0 else "[yellow]~ 无变化（文章已存在）[/yellow]"
    console.print(f"\nKB 总量：{before} → [bold]{after}[/bold]  {status}（+{delta} 块）")


if __name__ == "__main__":
    main()
