"""Test semantic search against ChromaDB."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.rule import Rule
from rich import box
from src.rag.embedder import KnowledgeBase

console = Console()

QUERIES = [
    "AI Agent 最新发展趋势是什么？",
    "RAG 技术有哪些改进？",
    "MCP 协议的核心特点是什么？",
]


def main():
    kb = KnowledgeBase()
    stats = kb.get_stats()
    console.print(Rule("[bold cyan]语义搜索测试[/bold cyan]"))
    console.print(f"集合：[cyan]{stats['collection_name']}[/cyan]  共 [bold]{stats['total_documents']}[/bold] 条文档\n")

    for query in QUERIES:
        console.print(f"[bold yellow]查询：{query}[/bold yellow]")
        results = kb.search(query, n_results=3)

        table = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold magenta", expand=True)
        table.add_column("排名", justify="center", width=4)
        table.add_column("匹配片段（前100字）", ratio=4)
        table.add_column("来源文件", ratio=2)
        table.add_column("距离", justify="right", width=8)

        for rank, r in enumerate(results, 1):
            snippet = r["text"][:100].replace("\n", " ") + "…"
            source = Path(r["metadata"].get("source", "")).name
            distance = f"{r['distance']:.4f}"
            table.add_row(str(rank), snippet, source, distance)

        console.print(table)

    console.print(Rule("[bold green]搜索测试完成[/bold green]"))


if __name__ == "__main__":
    main()
