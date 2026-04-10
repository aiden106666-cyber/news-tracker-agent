"""
AnalyzerAgent — 调用 1 次 Claude API，对知识库内容做主题分析。
输入：CollectorAgent 的 AgentMessage
输出：包含 topics 列表和 analysis_summary 的 AgentMessage
"""

import json
import re
import anthropic
from rich.console import Console

from src.agent import AgentMessage
from src.rag.embedder import KnowledgeBase
from src.utils.config import ANTHROPIC_API_KEY, MODEL

console = Console()

# 搜索知识库用的关键词组——覆盖科技/开发/产品三大方向
_SEARCH_QUERIES = [
    "AI 人工智能 技术趋势 大模型",
    "产品 应用 工具 发布 更新",
    "开发 编程 开源 框架",
]

_SYSTEM_PROMPT = (
    "你是一个专业的行业分析师。根据以下从知识库检索到的文章片段，"
    "提取本周的 3-5 个核心主题。\n\n"
    "严格按以下 JSON 格式输出，不要有任何额外文字：\n"
    "{\n"
    '  "topics": [\n'
    "    {\n"
    '      "name": "主题名称",\n'
    '      "key_points": ["要点1", "要点2", "要点3"],\n'
    '      "sources": ["来源文章标题或域名"]\n'
    "    }\n"
    "  ],\n"
    '  "analysis_summary": "一段话总结本周最值得关注的动态和整体态势"\n'
    "}"
)


def _extract_json(text: str) -> dict:
    """从 Claude 输出中提取 JSON，兼容 ```json ... ``` 包裹的情况。"""
    # 优先尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 提取 ```json ... ``` 块
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    # 提取第一个 { ... }
    match = re.search(r"\{[\s\S]+\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"无法从输出中提取 JSON：{text[:200]}")


class AnalyzerAgent:
    def __init__(self):
        self.kb = KnowledgeBase()
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def analyze(self, collector_message: AgentMessage) -> AgentMessage:
        stats = self.kb.get_stats()
        total = stats["total_documents"]
        console.print(f"\n[bold cyan]Analyzer[/bold cyan] 开始分析，知识库共 {total} 块文档")

        # ── Step 1：多关键词检索，汇总片段 ──────────────────────
        context_parts: list[str] = []
        seen: set[str] = set()   # 去重

        for query in _SEARCH_QUERIES:
            console.print(f"  [dim]搜索 →[/dim] {query}")
            results = self.kb.search(query, n_results=5)
            for r in results:
                snippet = r["text"][:400].replace("\n", " ")
                key = snippet[:80]   # 用前80字符做去重 key
                if key in seen:
                    continue
                seen.add(key)
                source = r["metadata"].get("source", "")
                context_parts.append(f"[来源: {source}]\n{snippet}")

        if not context_parts:
            return AgentMessage(
                sender="analyzer",
                status="error",
                error_msg="知识库中未检索到任何内容",
                content={"total_articles": total, "topics": [], "analysis_summary": ""},
            )

        context = "\n\n---\n\n".join(context_parts)
        console.print(f"  [dim]汇总 {len(context_parts)} 个片段，调用 Claude 分析…[/dim]")

        # ── Step 2：一次性调用 Claude API ────────────────────────
        user_message = (
            f"以下是从知识库检索到的文章片段（共 {len(context_parts)} 条）：\n\n"
            f"{context}\n\n"
            "请根据以上内容，提取本周 3-5 个核心主题，按指定 JSON 格式输出。"
        )

        response = self.client.messages.create(
            model=MODEL,
            max_tokens=2048,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw_output = response.content[0].text

        # ── Step 3：解析 JSON ─────────────────────────────────────
        try:
            parsed = _extract_json(raw_output)
        except ValueError as e:
            return AgentMessage(
                sender="analyzer",
                status="error",
                error_msg=str(e),
                content={"total_articles": total, "topics": [], "analysis_summary": ""},
            )

        topics = parsed.get("topics", [])
        summary = parsed.get("analysis_summary", "")

        console.print(f"  [green]✓[/green] 识别 {len(topics)} 个主题")
        for t in topics:
            console.print(f"    · [bold]{t['name']}[/bold]")

        return AgentMessage(
            sender="analyzer",
            status="success",
            content={
                "total_articles": total,
                "topics": topics,
                "analysis_summary": summary,
            },
        )
