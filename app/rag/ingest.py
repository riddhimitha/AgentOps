"""Document ingestion for the knowledge base."""

from pathlib import Path
from typing import List, Tuple

from app.rag.vectorstore import vector_store


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    words = text.split()
    chunks: List[str] = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
        if i >= len(words):
            break
    return chunks


def ingest_text(text: str, source: str) -> int:
    """Ingest a single document text into the vector store. Returns chunk count."""
    chunks = _chunk_text(text)
    metadatas = [{"source": source, "chunk": i} for i in range(len(chunks))]
    vector_store.add_documents(chunks, metadatas)
    return len(chunks)


def ingest_file(path: str | Path) -> int:
    """Ingest a markdown/text file into the vector store."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return ingest_text(text, source=str(path))


def ingest_directory(directory: str | Path, pattern: str = "*.md") -> int:
    """Ingest all matching files in a directory."""
    directory = Path(directory)
    total = 0
    for file in sorted(directory.rglob(pattern)):
        total += ingest_file(file)
    return total


def search_knowledge(query: str, top_k: int = 5) -> List[Tuple[str, dict, float]]:
    return vector_store.search(query, top_k=top_k)
