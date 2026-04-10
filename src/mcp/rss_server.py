"""
RSS 抓取 MCP Server — 暴露 3 个工具供 Claude 调用：
  - fetch_rss            : 解析 RSS Feed，返回文章列表
  - scrape_url           : 抓取网页并提取纯文本
  - ingest_to_knowledge_base : 文章切块并写入 ChromaDB
"""

import json
import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import feedparser
import httpx
from mcp.server.fastmcp import FastMCP

from src.rag.chunker import TextChunker
from src.rag.embedder import KnowledgeBase

mcp = FastMCP("news-tracker")

# ── 常量 ──────────────────────────────────────────────────────────────────────
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
_TIMEOUT = 10  # 秒
_TEXT_MAX_CHARS = 3000

# ── 工具实现 ──────────────────────────────────────────────────────────────────

@mcp.tool()
def fetch_rss(url: str, max_items: int = 10) -> str:
    """从 RSS 源获取最新文章列表，返回 JSON 格式。"""
    try:
        # feedparser 内部用 urllib，先用 httpx 下载原始内容规避超时问题
        with httpx.Client(headers=_HEADERS, timeout=_TIMEOUT, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
        feed = feedparser.parse(resp.text)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {url}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"请求失败: {e}"}, ensure_ascii=False)

    if feed.bozo and not feed.entries:
        return json.dumps({"error": f"RSS 解析失败: {feed.bozo_exception}"}, ensure_ascii=False)

    articles = []
    for entry in feed.entries[:max_items]:
        articles.append({
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "summary": _strip_html(entry.get("summary", ""))[:300],
            "published": entry.get("published", ""),
        })

    return json.dumps(
        {"feed_title": feed.feed.get("title", ""), "count": len(articles), "articles": articles},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def scrape_url(url: str) -> str:
    """抓取网页内容，提取纯文本（前 3000 字符）。"""
    try:
        with httpx.Client(headers=_HEADERS, timeout=_TIMEOUT, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
        text = _strip_html(resp.text)
        text = _collapse_whitespace(text)
        return text[:_TEXT_MAX_CHARS]
    except httpx.HTTPStatusError as e:
        return f"[错误] HTTP {e.response.status_code}: {url}"
    except httpx.TimeoutException:
        return f"[错误] 请求超时（>{_TIMEOUT}s）: {url}"
    except Exception as e:
        return f"[错误] 抓取失败: {e}"


@mcp.tool()
def ingest_to_knowledge_base(title: str, content: str, source: str) -> str:
    """将文章内容切分并写入 ChromaDB 知识库。"""
    if not content.strip():
        return json.dumps({"error": "content 为空，跳过入库"}, ensure_ascii=False)

    chunker = TextChunker()
    kb = KnowledgeBase()

    chunks = chunker.chunk_text(content, metadata={"source": source, "title": title})
    if not chunks:
        return json.dumps({"error": "切块结果为空"}, ensure_ascii=False)

    kb.add_documents(chunks)
    stats = kb.get_stats()

    return json.dumps(
        {
            "status": "ok",
            "title": title,
            "chunks_added": len(chunks),
            "kb_total": stats["total_documents"],
        },
        ensure_ascii=False,
    )


# ── 内部工具函数 ──────────────────────────────────────────────────────────────

def _strip_html(html: str) -> str:
    """去除 HTML 标签，保留纯文本。"""
    # 先把常见块级标签换成换行
    html = re.sub(r"<(br|p|div|li|tr|h[1-6])[^>]*>", "\n", html, flags=re.IGNORECASE)
    # 删除所有剩余标签
    html = re.sub(r"<[^>]+>", "", html)
    # 反转义常见 HTML 实体
    html = (
        html.replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&nbsp;", " ")
            .replace("&quot;", '"')
            .replace("&#39;", "'")
    )
    return html


def _collapse_whitespace(text: str) -> str:
    """合并连续空白行，去除行首尾空格。"""
    lines = [line.strip() for line in text.splitlines()]
    # 删除连续空行（保留单空行作为段落分隔）
    result = []
    prev_blank = False
    for line in lines:
        if line == "":
            if not prev_blank:
                result.append("")
            prev_blank = True
        else:
            result.append(line)
            prev_blank = False
    return "\n".join(result).strip()


if __name__ == "__main__":
    mcp.run(transport="stdio")
