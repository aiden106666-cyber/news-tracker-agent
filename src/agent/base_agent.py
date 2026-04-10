import json
import anthropic
from pathlib import Path
from rich.console import Console
from src.rag.embedder import KnowledgeBase
from src.utils.config import ANTHROPIC_API_KEY, MODEL
from src.mcp.rss_server import (
    fetch_rss as _fetch_rss,
    scrape_url as _scrape_url,
    ingest_to_knowledge_base as _ingest_to_knowledge_base,
)

console = Console()

SYSTEM_PROMPT = (
    "你是一个专业的行业动态追踪分析师。你有以下工具可用：\n"
    " - search_knowledge：搜索知识库中已有的文章\n"
    " - get_knowledge_stats：获取知识库统计信息\n"
    " - fetch_rss：从 RSS 源获取最新文章列表\n"
    " - scrape_url：抓取网页全文内容\n"
    " - ingest_to_knowledge_base：将文章存入知识库\n\n"
    "工作流程：\n"
    "1. 当用户要求获取最新新闻时，先用 fetch_rss 获取文章列表\n"
    "2. 用 scrape_url 获取感兴趣的文章全文\n"
    "3. 用 ingest_to_knowledge_base 将文章存入知识库\n"
    "4. 当用户提问时，用 search_knowledge 从知识库检索回答\n\n"
    "请用中文回答，保持专业但易懂的风格。"
)

TOOLS = [
    {
        "name": "search_knowledge",
        "description": "搜索知识库，返回与查询最相关的文章片段。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词或问题",
                },
                "top_k": {
                    "type": "integer",
                    "description": "返回的最大结果数，默认为 3",
                    "default": 3,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_knowledge_stats",
        "description": "获取知识库统计信息，包括文档总数和集合名称。",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "fetch_rss",
        "description": "从 RSS 源获取最新文章列表。用于获取行业新闻动态。",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "RSS Feed 的 URL 地址",
                },
                "max_items": {
                    "type": "integer",
                    "description": "最多返回的文章数量，默认为 5",
                    "default": 5,
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "scrape_url",
        "description": "抓取网页内容并提取纯文本。用于获取文章全文。",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要抓取的网页 URL",
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "ingest_to_knowledge_base",
        "description": "将文章切分并存入知识库。获取到文章全文后用此工具入库。",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "文章标题",
                },
                "content": {
                    "type": "string",
                    "description": "文章正文内容",
                },
                "source": {
                    "type": "string",
                    "description": "文章来源 URL",
                },
            },
            "required": ["title", "content", "source"],
        },
    },
]


class NewsTrackerAgent:
    def __init__(self):
        self.kb = KnowledgeBase()
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    # ── 工具实现 ──────────────────────────────────────────────
    def _tool_search_knowledge(self, query: str, top_k: int = 3) -> str:
        results = self.kb.search(query, n_results=top_k)
        if not results:
            return "知识库中未找到相关内容。"
        parts = []
        for i, r in enumerate(results, 1):
            filename = Path(r["metadata"].get("source", "")).name
            snippet = r["text"][:300].replace("\n", " ")
            parts.append(f"[{i}] 来源: {filename}\n{snippet}")
        return "\n\n".join(parts)

    def _tool_get_knowledge_stats(self) -> str:
        stats = self.kb.get_stats()
        return json.dumps(stats, ensure_ascii=False)

    def _tool_fetch_rss(self, url: str, max_items: int = 5) -> str:
        return _fetch_rss(url, max_items)

    def _tool_scrape_url(self, url: str) -> str:
        return _scrape_url(url)

    def _tool_ingest_to_knowledge_base(self, title: str, content: str, source: str) -> str:
        return _ingest_to_knowledge_base(title, content, source)

    def _dispatch_tool(self, name: str, inputs: dict) -> str:
        if name == "search_knowledge":
            return self._tool_search_knowledge(**inputs)
        if name == "get_knowledge_stats":
            return self._tool_get_knowledge_stats()
        if name == "fetch_rss":
            return self._tool_fetch_rss(**inputs)
        if name == "scrape_url":
            return self._tool_scrape_url(**inputs)
        if name == "ingest_to_knowledge_base":
            return self._tool_ingest_to_knowledge_base(**inputs)
        return f"未知工具: {name}"

    # ── Tool Use 循环 ─────────────────────────────────────────
    def chat(self, user_message: str) -> str:
        messages = [{"role": "user", "content": user_message}]

        while True:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            # 把 assistant 回复追加到历史
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                # 提取最终文本
                for block in response.content:
                    if hasattr(block, "text"):
                        return block.text
                return ""

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    # 打印工具调用过程
                    inputs_preview = json.dumps(block.input, ensure_ascii=False)
                    console.print(
                        f"  [dim]🔧 调用工具:[/dim] [yellow]{block.name}[/yellow]"
                        f"  [dim]{inputs_preview}[/dim]"
                    )

                    result_text = self._dispatch_tool(block.name, block.input)

                    # 结果摘要（前80字）
                    summary = result_text[:80].replace("\n", " ")
                    console.print(f"  [dim]   ↳ {summary}…[/dim]")

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    })

                messages.append({"role": "user", "content": tool_results})
                continue

            # 未预期的 stop_reason，退出
            break

        return ""
