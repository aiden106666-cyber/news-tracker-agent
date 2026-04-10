"""
ReporterAgent — 调用 1 次 Claude API，将分析结果渲染为 Markdown 周报。
输入：AnalyzerAgent 的 AgentMessage
输出：保存 .md 文件，返回包含 report_path 的 AgentMessage
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import anthropic
from rich.console import Console

from src.agent import AgentMessage
from src.utils.config import ANTHROPIC_API_KEY, MODEL

console = Console()

OUTPUTS_DIR = Path(__file__).parent.parent.parent / "outputs"

_SYSTEM_PROMPT = (
    "你是一个专业的行业周报编辑。根据提供的分析数据，生成一份结构化的 Markdown 周报。\n\n"
    "严格按以下格式输出，不要有任何额外说明：\n\n"
    "# 行业动态周报\n\n"
    "> 生成日期：{date}\n"
    "> 数据来源：{sources}\n"
    "> 文章总数：{total} 篇\n\n"
    "## 本周概要\n\n"
    "（一段话，概括本周最值得关注的动态）\n\n"
    "## 核心主题\n\n"
    "### 主题一：{主题名}\n\n"
    "- 要点1\n"
    "- 要点2\n\n"
    "> 来源：相关文章或域名\n\n"
    "（每个主题重复上述结构）\n\n"
    "## 趋势观察\n\n"
    "（2-3段，基于本周数据的趋势判断和前瞻）\n\n"
    "---\n\n"
    "*由 News Tracker Agent 自动生成*"
)


class ReporterAgent:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def generate_report(self, analyzer_message: AgentMessage) -> AgentMessage:
        c = analyzer_message.content
        topics = c.get("topics", [])
        summary = c.get("analysis_summary", "")
        total = c.get("total_articles", 0)

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        console.print(f"\n[bold cyan]Reporter[/bold cyan] 开始生成周报（{today}）")
        console.print(f"  [dim]主题数：{len(topics)}，知识库文档：{total} 块[/dim]")

        # ── 构造提示词 ────────────────────────────────────────────
        topics_json = json.dumps(topics, ensure_ascii=False, indent=2)
        user_message = (
            f"生成日期：{today}\n"
            f"文章总数：{total} 块文档\n\n"
            f"分析摘要：\n{summary}\n\n"
            f"核心主题（JSON）：\n{topics_json}\n\n"
            "请按系统提示中的格式生成完整 Markdown 周报。"
        )

        # ── 调用 Claude API（1次）────────────────────────────────
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        report_md = response.content[0].text.strip()

        # ── 保存文件 ──────────────────────────────────────────────
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = OUTPUTS_DIR / f"weekly_report_{today}.md"
        report_path.write_text(report_md, encoding="utf-8")

        char_count = len(report_md)
        console.print(
            f"  [green]✓[/green] 周报已保存：[bold]{report_path}[/bold]  "
            f"（{char_count} 字符，{len(topics)} 个主题）"
        )

        return AgentMessage(
            sender="reporter",
            status="success",
            content={
                "report_path":     str(report_path),
                "report_length":   char_count,
                "topics_covered":  len(topics),
            },
        )
