import chromadb
from rich.console import Console

console = Console()


class KnowledgeBase:
    def __init__(self, db_path: str = "./chroma_db", collection_name: str = "news_articles"):
        self._client = chromadb.PersistentClient(path=db_path)
        self._collection = self._client.get_or_create_collection(name=collection_name)

    def add_documents(self, chunks: list[dict]) -> None:
        if not chunks:
            return
        ids = [c["id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        console.print(f"  [green]✓[/green] 写入 {len(chunks)} 个 chunk")

    def search(self, query: str, n_results: int = 3) -> list[dict]:
        results = self._collection.query(query_texts=[query], n_results=n_results)
        output = []
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        for text, meta, dist in zip(docs, metas, distances):
            output.append({"text": text, "metadata": meta, "distance": dist})
        return output

    def get_stats(self) -> dict:
        return {
            "total_documents": self._collection.count(),
            "collection_name": self._collection.name,
        }
