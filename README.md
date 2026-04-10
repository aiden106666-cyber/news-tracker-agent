# news-tracker-agent

多 Agent 行业动态追踪系统。基于 Claude API 和 RAG（检索增强生成）技术，自动追踪、分析和总结特定行业的新闻动态。

## 架构

- `src/rag/` — 文档切分、向量嵌入、语义检索
- `src/agent/` — Agent 逻辑，调用 Claude API 生成分析
- `src/utils/` — 配置管理
- `data/sample_articles/` — 测试文章
- `chroma_db/` — ChromaDB 向量数据库持久化

## 快速开始

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入 ANTHROPIC_API_KEY
```

## 配置

| 变量 | 默认值 | 说明 |
|------|--------|------|
| CHUNK_SIZE | 500 | 文档切块大小（字符数） |
| CHUNK_OVERLAP | 50 | 切块重叠字符数 |
| TOP_K | 3 | 检索返回的最大块数 |
| MODEL | claude-sonnet-4-20250514 | 使用的 Claude 模型 |
