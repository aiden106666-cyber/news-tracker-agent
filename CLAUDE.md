# 行业动态追踪系统

多 Agent 行业动态追踪系统，自动采集 RSS → RAG 分析 → 生成周报。
技术栈：Python · Anthropic Claude · ChromaDB · Streamlit · MCP · feedparser

---

## 快速命令

```bash
# 生成周报（完整流水线：采集 → 分析 → 报告）
source venv/bin/activate && python scripts/run_pipeline.py

# 仅采集文章（不调 Claude API，不生成报告）
source venv/bin/activate && python scripts/test_collector.py

# 交互式 Agent 对话
source venv/bin/activate && python scripts/chat.py

# 搜索知识库
source venv/bin/activate && python scripts/search_test.py

# 端到端集成测试
source venv/bin/activate && python scripts/test_agent_e2e.py

# 启动可视化仪表盘
source venv/bin/activate && streamlit run scripts/dashboard.py --server.port 8502
```

---

## 开发约定

- **代码注释用中文，变量名用英文**
- **虚拟环境**：`venv/`，所有脚本必须在 venv 内运行
- **安装依赖**：必须加清华镜像源，否则超时

```bash
pip install <pkg> -i https://pypi.tuna.tsinghua.edu.cn/simple
```

- **模型**：`claude-sonnet-4-20250514`（见 `src/utils/config.py`）
- **API Key**：从 `.env` 加载，格式 `ANTHROPIC_API_KEY=sk-ant-...`，绝对不要硬编码

---

## 架构要点

**Agent 职责划分：**
- `CollectorAgent`：纯 Python 采集（feedparser + httpx），**不调用 Claude API**
- `AnalyzerAgent`：调用 **1 次** Claude API，提取主题趋势
- `ReporterAgent`：调用 **1 次** Claude API，生成 Markdown 周报
- `WeeklyReportPipeline`（`src/orchestrator/pipeline.py`）串联三个 Agent

**存储与去重：**
- ChromaDB 使用 `PersistentClient`，数据目录：`./chroma_db/`
- chunk id 用 `hashlib.md5` 基于内容生成（不是 uuid4），保证 `upsert` 幂等去重

**MCP：**
- `src/mcp/rss_server.py` 定义工具，当前通过直接 import 调用，未走 stdio 协议

**RSS 源配置：**
- 在 `scripts/run_pipeline.py` 顶部的列表中配置

**报告输出：**
- 周报保存至 `outputs/weekly_report_YYYYMMDD_HHMMSS.md`

---

## IMPORTANT：危险操作

- **IMPORTANT: 绝对不要删除 `chroma_db/` 目录**——包含所有历史文章的向量数据
- **IMPORTANT: 绝对不要将 `.env` 提交到 git**——含有 API Key
- **IMPORTANT: 安装依赖必须加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`**，否则超时失败
- **IMPORTANT: 所有 Python 脚本必须在激活 venv 后运行**

---

## 详细文档

- Skill 完整上下文（运行方式、Agent 流程）：@.claude/skills/news-tracker/SKILL.md
- Agent 间消息格式（`AgentMessage` 定义）：`src/agent/__init__.py`
