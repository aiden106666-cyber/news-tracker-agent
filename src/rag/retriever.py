from pathlib import Path
import anthropic
from src.rag.embedder import KnowledgeBase
from src.utils.config import TOP_K, MODEL, ANTHROPIC_API_KEY

SYSTEM_PROMPT = (
    "你是一个行业动态分析助手。请根据以下参考资料回答用户的问题。"
    "如果参考资料中没有相关信息，请明确说明。"
    "回答时请引用具体的信息来源。"
)


class RAGRetriever:
    def __init__(self, knowledge_base: KnowledgeBase):
        self.kb = knowledge_base
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def ask(self, question: str, top_k: int = TOP_K) -> dict:
        results = self.kb.search(question, n_results=top_k)

        sources = []
        context_parts = []
        for r in results:
            filename = Path(r["metadata"].get("source", "")).name
            if filename and filename not in sources:
                sources.append(filename)
            context_parts.append(f"[来源: {filename}]\n{r['text']}")

        context = "\n\n".join(context_parts)
        user_message = f"参考资料：\n{context}\n\n用户问题：{question}"

        response = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        return {
            "answer": response.content[0].text,
            "sources": sources,
            "question": question,
        }


# 保留旧函数供 base_agent.py 兼容调用
_kb = None


def _get_kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb


def retrieve(query: str, n_results: int = TOP_K) -> list[str]:
    results = _get_kb().search(query, n_results=n_results)
    return [r["text"] for r in results]
