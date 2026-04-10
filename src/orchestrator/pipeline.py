"""
WeeklyReportPipeline — 串行调度 Collector → Analyzer → Reporter。
"""

from rich.console import Console
from rich.rule import Rule
from rich.panel import Panel

from src.agent import AgentMessage
from src.agent.collector_agent import CollectorAgent
from src.agent.analyzer_agent import AnalyzerAgent
from src.agent.reporter_agent import ReporterAgent

console = Console()


class WeeklyReportPipeline:
    def __init__(self, rss_urls: list[str]):
        self.rss_urls = rss_urls
        self.collector = CollectorAgent(rss_urls)
        self.analyzer = AnalyzerAgent()
        self.reporter = ReporterAgent()

    def run(self) -> str:
        """一键运行完整流水线，返回生成的报告路径。出错时返回错误描述。"""
        console.print(Panel.fit(
            "[bold cyan]Weekly Report Pipeline[/bold cyan]\n"
            f"RSS 源：{', '.join(self.rss_urls)}",
            border_style="cyan",
        ))

        # ── Step 1: Collector ─────────────────────────────────────
        console.print(Rule("[bold yellow]Step 1 / 3  采集数据[/bold yellow]"))
        collector_msg = self.collector.collect()
        if collector_msg.status == "error":
            console.print(f"[red]采集失败：{collector_msg.error_msg}[/red]")
            return f"采集失败: {collector_msg.error_msg}"

        c = collector_msg.content
        console.print(
            f"\n[green]✓ Collector 完成[/green]  "
            f"采集 {c['articles_fetched']} 篇，"
            f"入库 {c['articles_ingested']} 篇，"
            f"来源：{', '.join(c['sources'])}"
        )

        # ── Step 2: Analyzer ─────────────────────────────────────
        console.print(Rule("[bold yellow]Step 2 / 3  主题分析[/bold yellow]"))
        analyzer_msg = self.analyzer.analyze(collector_msg)
        if analyzer_msg.status == "error":
            console.print(f"[red]分析失败：{analyzer_msg.error_msg}[/red]")
            return f"分析失败: {analyzer_msg.error_msg}"

        a = analyzer_msg.content
        console.print(
            f"\n[green]✓ Analyzer 完成[/green]  "
            f"识别 {len(a['topics'])} 个主题，"
            f"知识库 {a['total_articles']} 块"
        )

        # ── Step 3: Reporter ─────────────────────────────────────
        console.print(Rule("[bold yellow]Step 3 / 3  生成周报[/bold yellow]"))
        reporter_msg = self.reporter.generate_report(analyzer_msg)

        r = reporter_msg.content
        report_path = r["report_path"]

        console.print(Rule("[bold green]Pipeline 完成[/bold green]"))
        console.print(Panel.fit(
            f"[bold green]周报已生成[/bold green]\n\n"
            f"路径：[cyan]{report_path}[/cyan]\n"
            f"字符数：{r['report_length']}\n"
            f"主题数：{r['topics_covered']}",
            border_style="green",
        ))

        return report_path
