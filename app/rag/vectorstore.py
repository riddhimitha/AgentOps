"""Vector store backed by ChromaDB with an in-memory fallback."""

import os
from typing import List, Tuple

from app.config import settings
from app.rag.embeddings import embedding_provider


class VectorStore:
    def __init__(self) -> None:
        self.persist_dir = settings.chroma_persist_dir
        self._client = None
        self._collection = None
        self._docs: List[str] = []
        self._metadatas: List[dict] = []
        self._embeddings: List[List[float]] = []
        self._use_fallback = False

    def _init_chroma(self):
        try:
            import chromadb

            os.makedirs(self.persist_dir, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self.persist_dir)
            self._collection = self._client.get_or_create_collection(
                name="knowledge_base"
            )
            self._use_fallback = False
        except Exception:
            self._use_fallback = True

    def add_documents(self, documents: List[str], metadatas: List[dict]) -> None:
        if not self._collection and not self._use_fallback:
            self._init_chroma()

        embeddings = embedding_provider.embed(documents)

        if self._collection:
            ids = [f"doc-{i}" for i in range(len(documents))]
            self._collection.add(
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings,
                ids=ids,
            )
        else:
            self._docs.extend(documents)
            self._metadatas.extend(metadatas)
            self._embeddings.extend(embeddings)

    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, dict, float]]:
        if not self._collection and not self._use_fallback:
            self._init_chroma()

        query_embedding = embedding_provider.embed_query(query)

        if self._collection:
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]
            # Chroma returns distances; convert to similarity (1 - distance)
            return [
                (doc, meta, max(0.0, 1.0 - dist))
                for doc, meta, dist in zip(docs, metas, distances)
            ]

        # Fallback: cosine similarity against stored embeddings
        scored = [
            (
                doc,
                meta,
                embedding_provider.cosine_similarity(query_embedding, emb),
            )
            for doc, meta, emb in zip(self._docs, self._metadatas, self._embeddings)
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        return scored[:top_k]

    def count(self) -> int:
        if self._collection:
            return self._collection.count()
        return len(self._docs)


vector_store = VectorStore()
