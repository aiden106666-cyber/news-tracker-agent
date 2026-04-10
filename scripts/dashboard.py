"""
行业动态追踪 — 可视化仪表盘（Calm Tech 深色风）
运行：streamlit run scripts/dashboard.py --server.port 8502
"""

import sys
import os
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

# ── 页面配置（必须是第一个 st 调用）─────────────────────────────────────────
st.set_page_config(
    page_title="行业动态追踪",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════════════════
# 全局 CSS — Calm Tech 深色主题
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    /* ── 深色基础层 ── */
    .stApp { background-color: #0C0C10; }
    [data-testid="stHeader"] { background-color: #0C0C10; }
    [data-testid="stAppViewContainer"] { background-color: #0C0C10; }
    [data-testid="stSidebar"] {
        background-color: #12121A;
        border-right: 1px solid rgba(255,255,255,0.04);
    }
    section[data-testid="stMain"] > div { padding-top: 28px; }

    /* ── 隐藏默认 Streamlit 元素 ── */
    #MainMenu { visibility: hidden; }
    footer    { visibility: hidden; }
    header    { visibility: hidden; }
    [data-testid="stToolbar"] { display: none; }

    /* ── 全局字体 ── */
    html, body, [class*="css"] {
        color: #E8E8ED;
        font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", sans-serif;
    }

    /* ── 普通按钮 ── */
    .stButton > button {
        border-radius: 8px;
        border: 1px solid rgba(255,255,255,0.08) !important;
        background: transparent !important;
        color: #E8E8ED !important;
        font-weight: 500 !important;
        transition: all 0.25s ease !important;
    }
    .stButton > button:hover {
        border-color: #7B6EF6 !important;
        color: #7B6EF6 !important;
        background: rgba(123,110,246,0.06) !important;
    }

    /* ── 主行动按钮 ── */
    .stButton > button[kind="primary"] {
        background: #7B6EF6 !important;
        border: none !important;
        border-radius: 10px !important;
        height: 48px !important;
        font-size: 15px !important;
        font-weight: 600 !important;
        letter-spacing: 1px !important;
        color: white !important;
        transition: all 0.25s ease !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #6B5EE6 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 20px rgba(123,110,246,0.3) !important;
    }
    .stButton > button[kind="primary"]:active {
        transform: translateY(0) !important;
    }

    /* ── 文本输入框 ── */
    .stTextInput input {
        background: #1C1C28 !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        border-radius: 10px !important;
        color: #E8E8ED !important;
        padding: 12px 16px !important;
        font-size: 14px !important;
    }
    .stTextInput input:focus {
        border-color: #7B6EF6 !important;
        box-shadow: 0 0 0 2px rgba(123,110,246,0.12) !important;
    }
    .stTextInput input::placeholder { color: #3D3D50 !important; }
    .stTextInput label { color: #6B6B80 !important; }

    /* ── 文本区域 ── */
    .stTextArea textarea {
        background: #1C1C28 !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        border-radius: 8px !important;
        color: #E8E8ED !important;
    }
    .stTextArea label { color: #6B6B80 !important; }

    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: #161620 !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        border-radius: 8px !important;
        color: #E8E8ED !important;
    }
    [data-testid="stExpander"] {
        background: #161620;
        border: 1px solid rgba(255,255,255,0.05) !important;
        border-radius: 10px !important;
    }

    /* ── 下载按钮 ── */
    .stDownloadButton > button {
        background: transparent !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        border-radius: 8px !important;
        color: #E8E8ED !important;
    }
    .stDownloadButton > button:hover {
        border-color: #34D399 !important;
        color: #34D399 !important;
        background: rgba(52,211,153,0.06) !important;
    }

    /* ── 分隔线 ── */
    hr { border-color: rgba(255,255,255,0.04) !important; margin: 24px 0 !important; }

    /* ── Status widget ── */
    [data-testid="stStatusWidget"] {
        background: #161620;
        border: 1px solid rgba(255,255,255,0.05);
        border-radius: 10px;
    }

    /* ── Progress bar ── */
    .stProgress > div > div { background: #7B6EF6 !important; }

    /* ── Alert ── */
    [data-testid="stAlert"] {
        background: rgba(123,110,246,0.08) !important;
        border: 1px solid rgba(123,110,246,0.2) !important;
        border-radius: 8px !important;
        color: #E8E8ED !important;
    }

    /* ── 代码块 ── */
    .stCodeBlock { background: #161620 !important; border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# 常量定义
# ══════════════════════════════════════════════════════════════════════════════
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUTS_DIR  = PROJECT_ROOT / "outputs"
CHROMA_PATH  = PROJECT_ROOT / "chroma_db"

DEFAULT_RSS_URLS = [
    "https://www.ruanyifeng.com/blog/atom.xml",
    "https://www.v2ex.com/index.xml",
]

# 来源名称映射
SOURCE_NAMES = {
    "ruanyifeng": "阮一峰博客",
    "v2ex":       "V2EX",
    "sspai":      "少数派",
    "ai_agent":   "AI Agent",
    "rag_":       "RAG 技术",
    "mcp_":       "MCP 协议",
}

# 来源颜色映射
SOURCE_COLORS = {
    "阮一峰博客": "#60A5FA",
    "V2EX":       "#34D399",
    "少数派":     "#FBBF24",
    "AI Agent":   "#7B6EF6",
    "RAG 技术":   "#34D399",
    "MCP 协议":   "#FBBF24",
}
SOURCE_COLOR_DEFAULT = "#60A5FA"

# 话题覆盖度配置
TOPICS = [
    {"query": "AI Agent 智能代理 自主规划", "name": "AI 智能体", "color": "#7B6EF6"},
    {"query": "RAG 检索增强 向量",           "name": "RAG 技术",  "color": "#34D399"},
    {"query": "MCP 协议 工具调用",           "name": "MCP 生态",  "color": "#FBBF24"},
    {"query": "开源 GitHub 开发者",          "name": "开源动态",  "color": "#60A5FA"},
    {"query": "产品 应用 发布",              "name": "产品发布",  "color": "#F472B6"},
]

MODEL_NAME = "claude-sonnet-4-20250514"


# ══════════════════════════════════════════════════════════════════════════════
# 缓存资源
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_resource
def get_kb():
    from src.rag.embedder import KnowledgeBase
    return KnowledgeBase()


# ══════════════════════════════════════════════════════════════════════════════
# 工具函数
# ══════════════════════════════════════════════════════════════════════════════
def get_all_metadata(kb) -> list[dict]:
    """从 ChromaDB 读取全部元数据。"""
    try:
        result = kb._collection.get(include=["metadatas"])
        return result.get("metadatas", [])
    except Exception:
        return []


def compute_stats(kb) -> dict:
    """计算仪表盘核心指标。"""
    try:
        stats  = kb.get_stats()
        metas  = get_all_metadata(kb)
        # 去重文章数（按 source 字段去重）
        sources = {m.get("source", "") for m in metas if m.get("source")}
        # 最近更新时间
        times   = sorted([m.get("created_at", "") for m in metas if m.get("created_at")], reverse=True)
        last_iso = times[0] if times else ""
        return {
            "articles":    len(sources),
            "chunks":      stats["total_documents"],
            "rss_count":   len(DEFAULT_RSS_URLS),
            "last_iso":    last_iso,
        }
    except Exception:
        return {"articles": 0, "chunks": 0, "rss_count": len(DEFAULT_RSS_URLS), "last_iso": ""}


def hours_since_update(last_iso: str) -> float | None:
    """返回距上次更新的小时数，无数据返回 None。"""
    if not last_iso:
        return None
    try:
        dt = datetime.fromisoformat(last_iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        diff = datetime.now(timezone.utc) - dt
        return diff.total_seconds() / 3600
    except Exception:
        return None


def status_info(last_iso: str) -> tuple[str, str]:
    """根据上次更新时间返回 (颜色, 文本)。"""
    hours = hours_since_update(last_iso)
    if hours is None:
        return "#3D3D50", "暂无数据"
    if hours < 24:
        return "#34D399", "刚刚更新"
    days = int(hours / 24)
    if days <= 3:
        return "#FBBF24", f"{days} 天前更新"
    return "#F87171", f"{days} 天前更新"


def resolve_source_name(source: str) -> str:
    """将 source 字符串映射为可读来源名称。"""
    for key, name in SOURCE_NAMES.items():
        if key in source:
            return name
    return source[:12] if source else "未知"


def list_reports() -> list[Path]:
    """扫描 outputs/ 目录，按修改时间倒序返回报告文件。"""
    if not OUTPUTS_DIR.exists():
        return []
    return sorted(OUTPUTS_DIR.glob("weekly_report_*.md"),
                  key=lambda p: p.stat().st_mtime, reverse=True)


def topic_counts(kb) -> list[dict]:
    """统计各话题在知识库中的文章数量。"""
    results = []
    for t in TOPICS:
        try:
            hits = kb.search(t["query"], n_results=10)
            count = len(hits)
        except Exception:
            count = 0
        results.append({**t, "count": count})
    return results


# ══════════════════════════════════════════════════════════════════════════════
# Session State 初始化
# ══════════════════════════════════════════════════════════════════════════════
for _k, _v in {
    "search_query":   "",
    "search_results": [],
    "last_search":    "",
}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ══════════════════════════════════════════════════════════════════════════════
# 数据加载
# ══════════════════════════════════════════════════════════════════════════════
kb    = get_kb()
stats = compute_stats(kb)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 1：顶部标识栏
# ══════════════════════════════════════════════════════════════════════════════
head_l, head_r = st.columns([4, 1])

with head_l:
    st.markdown("""
    <div style="padding:12px 0;">
        <h1 style="font-size:22px; font-weight:600; color:#E8E8ED; margin:0;
                   font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;
                   letter-spacing:0.5px;">
            行业动态追踪
        </h1>
        <p style="font-size:13px; color:#6B6B80; margin:6px 0 0; letter-spacing:0.3px;">
            自动采集 · 智能分析 · 一键报告
        </p>
    </div>
    """, unsafe_allow_html=True)

with head_r:
    dot_color, dot_text = status_info(stats["last_iso"])
    now_str = datetime.now().strftime("%Y.%m.%d %H:%M")
    st.markdown(f"""
    <div style="text-align:right; padding:12px 0;">
        <p style="font-size:12px; color:{dot_color}; margin:0;">
            <span style="display:inline-block; width:6px; height:6px; border-radius:50%;
                         background:{dot_color}; margin-right:6px; vertical-align:middle;"></span>
            {dot_text}
        </p>
        <p style="font-size:11px; color:#3D3D50; margin:4px 0 0;">{now_str}</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown(
    '<hr style="margin:0 0 24px; border:none; border-top:1px solid rgba(255,255,255,0.05);">',
    unsafe_allow_html=True
)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 2：核心指标（一行三个）
# ══════════════════════════════════════════════════════════════════════════════
m1, m2, m3 = st.columns(3)

def metric_card(value, label):
    return f"""
    <div style="background:#161620; border:1px solid rgba(255,255,255,0.05);
                border-radius:12px; padding:20px 24px;">
        <p style="font-family:'SF Mono','JetBrains Mono','Fira Code',monospace;
                  font-size:32px; font-weight:600; color:#E8E8ED; margin:0;
                  letter-spacing:-0.5px;">
            {value}
        </p>
        <p style="font-size:12px; color:#6B6B80; margin:6px 0 0; letter-spacing:0.5px;">
            {label}
        </p>
    </div>
    """

with m1:
    st.markdown(metric_card(stats["articles"], "收录文章"), unsafe_allow_html=True)
with m2:
    st.markdown(metric_card(f"{stats['chunks']:,}", "知识单元"), unsafe_allow_html=True)
with m3:
    st.markdown(metric_card(stats["rss_count"], "数据源"), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 3：主行动按钮
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div style="margin-top:20px;"></div>', unsafe_allow_html=True)

st.markdown("""
<div style="background:#161620; border:1px solid rgba(255,255,255,0.05);
            border-radius:14px; padding:28px 28px 0; text-align:center;">
    <p style="font-size:14px; color:#6B6B80; margin:0 0 16px; letter-spacing:0.3px;">
        一键启动采集 → 分析 → 生成流水线
    </p>
</div>
""", unsafe_allow_html=True)

# 放按钮到卡片内（用 padding 容器包裹）
btn_wrap_l, btn_wrap_c, btn_wrap_r = st.columns([1, 2, 1])
with btn_wrap_c:
    run_pipeline = st.button("生成本周报告", type="primary", use_container_width=True, key="btn_pipeline")

st.markdown("""
<div style="background:#161620; border:1px solid rgba(255,255,255,0.05);
            border-top:none; border-radius:0 0 14px 14px;
            padding:0 28px 24px; text-align:center;">
    <p style="font-size:11px; color:#3D3D50; margin:12px 0 0;">
        预计 2-3 分钟 &nbsp;·&nbsp; 2 次 API 调用 &nbsp;·&nbsp; 采集 + 分析 + 报告
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown('<div style="margin-bottom:20px;"></div>', unsafe_allow_html=True)


# ── 生成周报逻辑 ─────────────────────────────────────────────────────────────
if run_pipeline:
    try:
        from src.orchestrator.pipeline import WeeklyReportPipeline

        with st.status("正在生成本周报告...", expanded=True) as status:
            st.write("正在从 RSS 源采集最新文章...")
            pipeline = WeeklyReportPipeline(DEFAULT_RSS_URLS)
            col_msg  = pipeline.collector.collect()
            if col_msg.status == "error":
                status.update(label="采集失败", state="error")
                st.error(f"采集失败：{col_msg.error_msg}")
                st.stop()
            n_articles = col_msg.content.get("articles_ingested", 0)
            st.write(f"采集完成 — 获取了 {n_articles} 篇文章")
            time.sleep(0.5)

            st.write("正在分析主题趋势...")
            ana_msg = pipeline.analyzer.analyze(col_msg)
            if ana_msg.status == "error":
                status.update(label="分析失败", state="error")
                st.error(f"分析失败：{ana_msg.error_msg}")
                st.stop()
            n_topics = len(ana_msg.content.get("topics", []))
            st.write(f"分析完成 — 发现 {n_topics} 个核心主题")
            time.sleep(0.5)

            st.write("正在撰写周报...")
            rep_msg = pipeline.reporter.generate_report(ana_msg)
            st.write("报告已生成")
            status.update(label="周报生成完成", state="complete")

        r           = rep_msg.content
        report_path = Path(r["report_path"])
        report_text = report_path.read_text(encoding="utf-8")
        report_file = report_path.name

        st.markdown("---")
        st.markdown("#### 报告预览")
        preview_len = min(800, len(report_text))
        if len(report_text) > preview_len:
            st.markdown(report_text[:preview_len] + "\n\n...")
        else:
            st.markdown(report_text)

        col_dl, col_cp = st.columns(2)
        with col_dl:
            st.download_button(
                "下载完整报告", report_text,
                file_name=report_file, mime="text/markdown",
                key="dl_new_report",
            )
        with col_cp:
            st.code(report_text, language="markdown")

        st.cache_resource.clear()

    except Exception as e:
        st.error(f"生成周报时出错：{e}")


# ══════════════════════════════════════════════════════════════════════════════
# 区域 4：搜索栏
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div style="margin-top:28px;"></div>', unsafe_allow_html=True)

query_input = st.text_input(
    "搜索",
    placeholder="输入关键词搜索知识库...",
    label_visibility="collapsed",
    key="search_input",
)

# 触发搜索
if query_input.strip() and query_input.strip() != st.session_state.last_search:
    try:
        results = kb.search(query_input.strip(), n_results=5)
        st.session_state.search_results = results
        st.session_state.search_query   = query_input.strip()
        st.session_state.last_search    = query_input.strip()
    except Exception as e:
        st.error(f"搜索出错：{e}")

# 清空搜索
if not query_input.strip() and st.session_state.last_search:
    st.session_state.search_results = []
    st.session_state.search_query   = ""
    st.session_state.last_search    = ""

# 渲染搜索结果
if st.session_state.search_results:
    results  = st.session_state.search_results
    # 计算最大距离用于相似度百分比
    dists    = [r.get("distance", 1.0) for r in results if r.get("distance") is not None]
    max_dist = max(dists) if dists else 1.0
    if max_dist == 0:
        max_dist = 1.0

    for r in results:
        source    = r["metadata"].get("source", "")
        src_name  = resolve_source_name(source)
        color     = SOURCE_COLORS.get(src_name, SOURCE_COLOR_DEFAULT)
        snippet   = r["text"][:120].replace("\n", " ")
        dist      = r.get("distance", max_dist)
        sim_pct   = int((1 - dist / max_dist) * 100)

        st.markdown(f"""
        <div style="background:#161620; border:1px solid rgba(255,255,255,0.05);
                    border-left:3px solid {color}; border-radius:0 8px 8px 0;
                    padding:14px 16px; margin:8px 0;">
            <div style="margin:0 0 8px;">
                <span style="font-size:11px; padding:2px 10px; border-radius:4px;
                             background:{color}15; color:{color}; letter-spacing:0.3px;">
                    {src_name}
                </span>
            </div>
            <p style="font-size:13px; color:#A1A1B5; line-height:1.7; margin:0 0 10px;">
                {snippet}...
            </p>
            <div style="display:flex; align-items:center; gap:10px;">
                <div style="flex:1; height:3px; background:rgba(255,255,255,0.04);
                            border-radius:2px; overflow:hidden;">
                    <div style="width:{sim_pct}%; height:100%;
                                background:{color}; border-radius:2px; opacity:0.7;"></div>
                </div>
                <span style="font-size:11px; color:#3D3D50; min-width:36px; text-align:right;">
                    {sim_pct}%
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)

elif query_input.strip() and not st.session_state.search_results:
    st.markdown("""
    <div style="text-align:center; padding:32px; color:#3D3D50;">
        <p style="font-size:14px; margin:0;">未找到相关内容</p>
        <p style="font-size:12px; margin:6px 0 0;">试试其他关键词，或先采集更多文章</p>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 5：话题覆盖度
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div style="margin-top:32px;"></div>', unsafe_allow_html=True)

st.markdown("""
<p style="font-size:15px; font-weight:600; color:#E8E8ED; margin:0 0 4px; letter-spacing:0.3px;">
    话题覆盖度
</p>
<p style="font-size:12px; color:#3D3D50; margin:0 0 16px;">
    知识库中各领域的文章分布
</p>
""", unsafe_allow_html=True)

topic_data = topic_counts(kb)
max_count  = max((t["count"] for t in topic_data), default=1) or 1

for t in topic_data:
    pct = int(t["count"] / max_count * 100)
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:12px; margin:10px 0;">
        <span style="font-size:13px; color:#6B6B80; min-width:72px; letter-spacing:0.3px;">
            {t['name']}
        </span>
        <div style="flex:1; height:6px; background:rgba(255,255,255,0.03);
                    border-radius:3px; overflow:hidden;">
            <div style="width:{pct}%; height:100%; background:{t['color']};
                        border-radius:3px; opacity:0.85;"></div>
        </div>
        <span style="font-family:'SF Mono',monospace; font-size:11px;
                     color:#3D3D50; min-width:24px; text-align:right;">
            {t['count']}
        </span>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 6：历史报告
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div style="margin-top:28px;"></div>', unsafe_allow_html=True)

st.markdown("""
<p style="font-size:15px; font-weight:600; color:#E8E8ED; margin:0 0 4px; letter-spacing:0.3px;">
    历史报告
</p>
<p style="font-size:12px; color:#3D3D50; margin:0 0 16px;">
    点击展开查看完整内容
</p>
""", unsafe_allow_html=True)

reports = list_reports()

if not reports:
    st.markdown("""
    <div style="background:#161620; border:1px solid rgba(255,255,255,0.05);
                border-radius:12px; padding:40px; text-align:center;">
        <p style="font-size:14px; color:#6B6B80; margin:0;">还没有生成过周报</p>
        <p style="font-size:12px; color:#3D3D50; margin:8px 0 0;">
            点击上方「生成本周报告」开始
        </p>
    </div>
    """, unsafe_allow_html=True)
else:
    for rp in reports:
        date_str = rp.stem.replace("weekly_report_", "")
        size_kb  = rp.stat().st_size / 1024
        content  = rp.read_text(encoding="utf-8")

        with st.expander(f"{date_str} 周报  ·  {size_kb:.1f} KB"):
            st.download_button(
                "下载完整报告",
                data=content,
                file_name=rp.name,
                mime="text/markdown",
                key=f"dl_{rp.name}",
            )
            st.markdown(content)


# ══════════════════════════════════════════════════════════════════════════════
# 区域 7：页脚
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div style="text-align:center; padding:40px 0 20px;">
    <p style="font-size:11px; color:#2A2A38; letter-spacing:2px;">
        行业动态追踪 v1.0 — 自动采集 · 智能分析 · 一键报告
    </p>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 侧边栏：RSS 设置 + 系统信息（默认收起）
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 设置")

    st.markdown("**RSS 数据源**")
    rss_text = st.text_area(
        "每行一个 URL",
        value="\n".join(DEFAULT_RSS_URLS),
        height=120,
        key="sidebar_rss",
    )

    if st.button("仅采集数据", key="sidebar_collect"):
        urls = [u.strip() for u in rss_text.strip().split("\n") if u.strip()]
        try:
            from src.agent.collector_agent import CollectorAgent
            collector = CollectorAgent(urls)
            with st.spinner("采集中..."):
                result = collector.collect()
            if result.status == "success":
                st.success(f"采集完成：{result.content['articles_ingested']} 篇入库")
                st.cache_resource.clear()
            else:
                st.error(f"采集失败：{result.error_msg}")
        except Exception as e:
            st.error(f"出错：{e}")

    st.markdown("---")
    st.markdown("**系统信息**")
    st.caption(f"嵌入模型：all-MiniLM-L6-v2")
    st.caption(f"LLM：{MODEL_NAME}")
    st.caption(f"数据库：./chroma_db/")
    st.caption(f"Python：{sys.version.split()[0]}")
