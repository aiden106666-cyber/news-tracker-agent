"""
端到端测试：验证 抓取→入库→检索 完整闭环。
直接调用 NewsTrackerAgent.chat()，模拟四条用户消息。
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rich.console import Console
from rich.rule import Rule
from rich.panel import Panel
from src.agent.base_agent import NewsTrackerAgent

console = Console()

# 测试 1-2 在同一个 Agent 实例里用多轮对话跑，保留上下文
# 测试 3-4 复用同一实例，知识库状态已被测试 2 修改

def main():
    console.print(Panel.fit(
        "[bold cyan]Agent 端到端测试[/bold cyan]\n抓取 → 入库 → 检索 闭环验证",
        border_style="cyan",
    ))

    agent = NewsTrackerAgent()

    # ── 测试 1：fetch_rss ──────────────────────────────────────
    label, q = "测试 1", "帮我从 https://sspai.com/feed 抓取最新 5 篇文章"
    console.print(Rule(f"[bold yellow]{label}[/bold yellow]"))
    console.print(f"[bold blue]用户：[/bold blue]{q}\n")
    console.print(f"\n[green]{agent.chat(q)}[/green]")

    # ── 测试 2：scrape_url + ingest（带上具体 URL）─────────────
    label = "测试 2"
    q = (
        "抓取这篇文章的全文并存入知识库：\n"
        "标题：回望日系手机的「加拉帕戈斯」时代\n"
        "URL：https://sspai.com/prime/story/a-look-at-the-galapagos-era-of-japanese-cellphones"
    )
    console.print(Rule(f"[bold yellow]{label}[/bold yellow]"))
    console.print(f"[bold blue]用户：[/bold blue]{q}\n")
    console.print(f"\n[green]{agent.chat(q)}[/green]")

    # ── 测试 3：get_knowledge_stats ────────────────────────────
    label, q = "测试 3", "知识库现在有多少文章了？"
    console.print(Rule(f"[bold yellow]{label}[/bold yellow]"))
    console.print(f"[bold blue]用户：[/bold blue]{q}\n")
    console.print(f"\n[green]{agent.chat(q)}[/green]")

    # ── 测试 4：search_knowledge ───────────────────────────────
    label, q = "测试 4", "搜索一下知识库里关于日系手机或加拉帕戈斯的内容"
    console.print(Rule(f"[bold yellow]{label}[/bold yellow]"))
    console.print(f"[bold blue]用户：[/bold blue]{q}\n")
    console.print(f"\n[green]{agent.chat(q)}[/green]")

    console.print(Rule("[bold green]全部测试完成[/bold green]"))


if __name__ == "__main__":
    main()
