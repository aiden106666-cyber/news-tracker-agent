"""Ingest all articles from data/sample_articles/ into ChromaDB."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from rich.console import Console
from rich.rule import Rule
from src.rag.chunker import TextChunker
from src.rag.embedder import KnowledgeBase

ARTICLES_DIR = Path(__file__).parent.parent / "data" / "sample_articles"

console = Console()


def main():
    console.print(Rule("[bold cyan]ChromaDB 入库脚本[/bold cyan]"))

    chunker = TextChunker()
    kb = KnowledgeBase()

    txt_files = sorted(ARTICLES_DIR.glob("*.txt"))
    if not txt_files:
        console.print("[red]未找到任何 .txt 文件，请检查 data/sample_articles/ 目录[/red]")
        return

    total_chunks = 0
    for filepath in txt_files:
        console.print(f"\n[bold]{filepath.name}[/bold]")
        chunks = chunker.chunk_file(str(filepath))
        kb.add_documents(chunks)
        total_chunks += len(chunks)

    stats = kb.get_stats()
    console.print(Rule())
    console.print(f"[bold green]入库完成[/bold green]")
    console.print(f"  文章数    : {len(txt_files)}")
    console.print(f"  本次 chunk: {total_chunks}")
    console.print(f"  集合总量  : {stats['total_documents']} 条")
    console.print(f"  集合名称  : {stats['collection_name']}")


if __name__ == "__main__":
    main()
