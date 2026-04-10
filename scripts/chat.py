"""Interactive Agent chat interface."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rich.console import Console
from rich.rule import Rule
from rich.panel import Panel
from src.agent.base_agent import NewsTrackerAgent

console = Console()


RSS_SOURCES = [
    ("阮一峰博客",   "https://www.ruanyifeng.com/blog/atom.xml"),
    ("V2EX 最热",   "https://www.v2ex.com/index.xml"),
    ("InfoQ 中文",  "https://www.infoq.cn/feed"),
    ("SegmentFault", "https://segmentfault.com/feeds"),
]


def main():
    agent = NewsTrackerAgent()
    stats = agent.kb.get_stats()

    rss_lines = "\n".join(
        f"  [dim]·[/dim] {name}  [dim]{url}[/dim]"
        for name, url in RSS_SOURCES
    )
    console.print(Panel.fit(
        f"[bold cyan]行业动态追踪 Agent[/bold cyan]\n"
        f"知识库：[green]{stats['collection_name']}[/green]  "
        f"共 [bold]{stats['total_documents']}[/bold] 个文档块\n\n"
        f"[bold]可用 RSS 源：[/bold]\n{rss_lines}\n\n"
        f"[dim]示例：帮我从 https://sspai.com/feed 抓取最新 5 篇文章[/dim]\n"
        f"[dim]你可以让我抓取 RSS 新闻并存入知识库[/dim]\n\n"
        f"输入 [yellow]quit[/yellow] 退出",
        border_style="cyan",
    ))

    while True:
        console.print()
        try:
            question = console.input("[bold blue]你的问题：[/bold blue]").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            console.print("[dim]再见！[/dim]")
            break

        console.print(Rule(style="dim"))
        console.print("[dim]思考中…[/dim]")
        answer = agent.chat(question)
        console.print(f"\n[green]{answer}[/green]")
        console.print(Rule(style="dim"))


if __name__ == "__main__":
    main()
