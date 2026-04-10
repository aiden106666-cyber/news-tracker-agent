import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich import box
from src.rag.chunker import TextChunker

ARTICLES_DIR = Path(__file__).parent.parent / "data" / "sample_articles"


def test_chunker():
    chunker = TextChunker()
    console = Console()
    articles = sorted(ARTICLES_DIR.glob("*.txt"))

    console.print("\n[bold cyan]== TextChunker 切分测试 ==[/bold cyan]\n")

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("文章文件", style="cyan", min_width=30)
    table.add_column("标题", min_width=24)
    table.add_column("总字数", justify="right")
    table.add_column("切块数", justify="right")
    table.add_column("各块字数", min_width=30)

    all_passed = True
    for filepath in articles:
        chunks = chunker.chunk_file(str(filepath))
        total_chars = len(filepath.read_text(encoding="utf-8"))
        chunk_sizes = [len(c["text"]) for c in chunks]
        title = chunks[0]["metadata"]["title"] if chunks else ""
        chunk_sizes_str = ", ".join(str(s) for s in chunk_sizes)

        table.add_row(
            filepath.name,
            title[:22] + ("…" if len(title) > 22 else ""),
            str(total_chars),
            str(len(chunks)),
            chunk_sizes_str,
        )

        # 基本断言
        assert len(chunks) > 0, f"{filepath.name} 未生成任何 chunk"
        for i, chunk in enumerate(chunks):
            assert "id" in chunk and chunk["id"], "缺少 id"
            assert "text" in chunk and chunk["text"], "缺少 text"
            assert chunk["metadata"]["chunk_index"] == i, "chunk_index 错误"
            assert chunk["metadata"]["total_chunks"] == len(chunks), "total_chunks 错误"
            assert chunk["metadata"]["title"], "缺少 title"
            assert chunk["metadata"]["source"], "缺少 source"
            assert chunk["metadata"]["created_at"], "缺少 created_at"

    console.print(table)

    if all_passed:
        console.print("\n[bold green]所有断言通过 ✓[/bold green]\n")

    # 打印第一篇文章第一个 chunk 的详细内容作为示例
    first_file = articles[0]
    first_chunks = chunker.chunk_file(str(first_file))
    console.print(f"[bold]示例 — {first_file.name} 第 1 块：[/bold]")
    console.print(f"  id          : {first_chunks[0]['id']}")
    console.print(f"  chunk_index : {first_chunks[0]['metadata']['chunk_index']}")
    console.print(f"  total_chunks: {first_chunks[0]['metadata']['total_chunks']}")
    console.print(f"  created_at  : {first_chunks[0]['metadata']['created_at']}")
    console.print(f"  text[:80]   : {first_chunks[0]['text'][:80]}…\n")


if __name__ == "__main__":
    test_chunker()
