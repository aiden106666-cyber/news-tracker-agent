import uuid
from datetime import datetime, timezone
from src.utils.config import CHUNK_SIZE, CHUNK_OVERLAP


class TextChunker:
    def chunk_text(self, text: str, metadata: dict) -> list[dict]:
        """Split text into overlapping chunks with metadata."""
        raw_chunks = []
        start = 0
        while start < len(text):
            raw_chunks.append(text[start:start + CHUNK_SIZE])
            start += CHUNK_SIZE - CHUNK_OVERLAP

        total = len(raw_chunks)
        created_at = datetime.now(timezone.utc).isoformat()

        return [
            {
                "id": str(uuid.uuid4()),
                "text": chunk,
                "metadata": {
                    "source": metadata.get("source", ""),
                    "title": metadata.get("title", ""),
                    "chunk_index": i,
                    "total_chunks": total,
                    "created_at": created_at,
                },
            }
            for i, chunk in enumerate(raw_chunks)
        ]

    def chunk_file(self, filepath: str) -> list[dict]:
        """Read a .txt or .md file and chunk its contents."""
        with open(filepath, encoding="utf-8") as f:
            content = f.read()

        lines = content.splitlines()
        title = lines[0].lstrip("#").strip() if lines else ""
        text = content

        metadata = {"source": filepath, "title": title}
        return self.chunk_text(text, metadata)
