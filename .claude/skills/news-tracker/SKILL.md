---
name: news-tracker
description: 行业动态追踪与周报生成技能。使用本地 multi-Agent 流水线自动完成 RSS 采集、RAG 分析、结构化周报生成。当用户提到"生成周报"、"行业动态"、"新闻追踪"、"本周报告"、"news tracker"、"weekly report"、"抓取新闻"、"最新动态"等相关词汇时，立即使用此技能。即使用户只是说"跑一下周报"或"看看最近有什么新闻"也应触发。也适用于用户想要从 RSS 源采集文章、分析行业趋势、或基于知识库回答问题的场景。
---

# 行业动态追踪与周报生成

本技能调用 news-tracker-agent 项目的 multi-Agent 流水线，自动完成：数据采集→主题分析→周报生成。

## 前置条件

- 项目路径：确认当前在 news-tracker-agent 项目目录下
- 虚拟环境：需要激活 venv（source venv/bin/activate）
- API Key：.env 中已配置 ANTHROPIC_API_KEY
- 依赖：chromadb, anthropic, feedparser, httpx, mcp, rich 已安装

## 可用命令

### 命令 1：生成完整周报（最常用）

当用户说"生成周报"、"本周报告"、"跑一下流水线"时执行：

```bash
cd /Users/yushengqi/news-tracker-agent
source venv/bin/activate
python scripts/run_pipeline.py
```

执行流程：
1. CollectorAgent 从 RSS 源批量采集文章（零 API 调用）
2. AnalyzerAgent 检索知识库，提取 3-5 个核心主题（1 次 API 调用）
3. ReporterAgent 生成结构化 Markdown 周报（1 次 API 调用）
4. 报告保存到 outputs/weekly_report_{日期}.md

完成后告诉用户：
- 报告路径
- 采集了多少篇文章
- 发现了几个主题
- 总 API 调用次数（通常 2 次）

### 命令 2：仅采集数据

当用户说"抓取新闻"、"更新知识库"、"采集文章"时执行：

```bash
cd /Users/yushengqi/news-tracker-agent
source venv/bin/activate
python -c "
import sys; sys.path.insert(0, '.')
from src.agent.collector_agent import CollectorAgent
collector = CollectorAgent([
    'https://www.ruanyifeng.com/blog/atom.xml',
    'https://www.v2ex.com/index.xml',
])
result = collector.collect()
print(f'采集完成: {result.content}')
"
```

### 命令 3：搜索知识库

当用户说"搜索一下"、"知识库里有没有"、"查一下 XXX"时执行：

```bash
cd /Users/yushengqi/news-tracker-agent
source venv/bin/activate
python -c "
import sys; sys.path.insert(0, '.')
from src.rag.embedder import KnowledgeBase
kb = KnowledgeBase()
results = kb.search('用户的搜索词', n_results=5)
for r in results:
    print(f'[{r[\"metadata\"][\"source\"]}] {r[\"text\"][:100]}...')
"
```

### 命令 4：交互式对话

当用户想和 Agent 自由对话时：

```bash
cd /Users/yushengqi/news-tracker-agent
source venv/bin/activate
python scripts/chat.py
```

## RSS 源配置

默认 RSS 源（可在 scripts/run_pipeline.py 中修改）：
- 阮一峰博客：https://www.ruanyifeng.com/blog/atom.xml
- V2EX 热门：https://www.v2ex.com/index.xml

可添加的源：
- InfoQ 中文：https://www.infoq.cn/feed
- SegmentFault：https://segmentfault.com/feeds
- CoolShell：https://coolshell.cn/feed

## 输出格式

周报保存为 Markdown 文件，结构：

```markdown
# 行业动态周报

> 生成日期：YYYY-MM-DD
> 数据来源：RSS 源域名列表
> 文章总数：N 篇

## 本周概要

一段话概括本周最值得关注的动态。

## 核心主题

### 主题一：{名称}

- 要点 1
- 要点 2
- 要点 3

> 来源：相关文章标题或域名

（每个主题重复上述结构，共 3-5 个）

## 趋势观察

基于本周数据的趋势判断和前瞻分析。

---

*由 News Tracker Agent 自动生成*
```

## 项目结构速览

```
news-tracker-agent/
├── src/
│   ├── agent/
│   │   ├── __init__.py          # AgentMessage 消息格式
│   │   ├── base_agent.py        # 交互式 Agent（5 个工具）
│   │   ├── collector_agent.py   # 采集 Agent（零 API 调用）
│   │   ├── analyzer_agent.py    # 分析 Agent（1 次 API）
│   │   └── reporter_agent.py    # 报告 Agent（1 次 API）
│   ├── mcp/
│   │   └── rss_server.py        # FastMCP Server（3 个工具）
│   ├── orchestrator/
│   │   └── pipeline.py          # Pipeline 串行调度器
│   └── rag/
│       ├── chunker.py           # 文本切块
│       ├── embedder.py          # ChromaDB 向量存储
│       └── retriever.py         # RAG 检索
├── scripts/
│   ├── run_pipeline.py          # 一键运行入口
│   ├── chat.py                  # 交互式对话
│   ├── ingest.py                # 手动入库
│   ├── test_collector.py        # Collector 测试
│   ├── test_mcp.py              # MCP 函数测试
│   └── test_agent_e2e.py        # 端到端测试
├── outputs/                     # 生成的周报存放目录
├── chroma_db/                   # ChromaDB 持久化目录
├── data/sample_articles/        # 示例文章
└── .env                         # ANTHROPIC_API_KEY
```

## 常见问题

**Q: RSS 源超时怎么办？**
先用以下命令探活：
```bash
python -c "import httpx; r = httpx.get('RSS_URL', timeout=8); print(r.status_code)"
```
超时则换备用源，或检查网络。

**Q: ChromaDB 数据如何重置？**
删除 `chroma_db/` 目录，再重新运行 `scripts/ingest.py` 导入示例文章。

**Q: 如何增加 RSS 源？**
编辑 `scripts/run_pipeline.py` 中的 `RSS_URLS` 列表。
