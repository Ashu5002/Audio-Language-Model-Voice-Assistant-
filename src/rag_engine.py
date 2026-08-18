"""
rag_engine.py - Local Retrieval Augmented Generation for ALM.

Primary mode:
    ChromaDB vector database + sentence-transformer embeddings.

Fallback mode:
    TF-IDF retrieval with scikit-learn, so the app still works when vector DB
    packages are unavailable on a free deployment server.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


RAG_DOCS_DIR = Path(os.getenv("RAG_DOCS_DIR", "data/rag_docs"))
RAG_VECTOR_DIR = Path(os.getenv("RAG_VECTOR_DIR", "data/vector_store"))
RAG_COLLECTION = os.getenv("RAG_COLLECTION", "alm_local_knowledge")
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "3"))
RAG_MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.08"))
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "all-MiniLM-L6-v2")


@dataclass
class RagMatch:
    source: str
    score: float
    text: str


class LocalRagEngine:
    def __init__(self, docs_dir: Path = RAG_DOCS_DIR, vector_dir: Path = RAG_VECTOR_DIR):
        self.docs_dir = docs_dir
        self.vector_dir = vector_dir
        self.mode: Literal["vector_db", "tfidf"] = "tfidf"
        self._loaded = False
        self._chunks: list[dict[str, str]] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._embedder = None
        self._collection = None

    def _load_documents(self) -> None:
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.vector_dir.mkdir(parents=True, exist_ok=True)
        self._chunks = self._read_chunks()

        if self._chunks and self._try_load_vector_db():
            self.mode = "vector_db"
        else:
            self.mode = "tfidf"
            self._load_tfidf_index()

        self._loaded = True

    def _read_chunks(self) -> list[dict[str, str]]:
        chunks: list[dict[str, str]] = []
        for path in sorted(self.docs_dir.glob("*")):
            if path.suffix.lower() not in {".txt", ".md"} or not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for idx, chunk in enumerate(self._chunk_text(text)):
                chunks.append({
                    "id": self._chunk_id(path.name, idx, chunk),
                    "source": f"{path.name}#{idx + 1}",
                    "text": chunk,
                })
        return chunks

    @staticmethod
    def _chunk_id(filename: str, idx: int, text: str) -> str:
        digest = hashlib.sha1(f"{filename}:{idx}:{text}".encode("utf-8")).hexdigest()
        return digest[:24]

    @staticmethod
    def _chunk_text(text: str, max_words: int = 140, overlap: int = 30) -> list[str]:
        clean = re.sub(r"\s+", " ", text).strip()
        if not clean:
            return []

        words = clean.split()
        chunks: list[str] = []
        step = max(1, max_words - overlap)
        for start in range(0, len(words), step):
            chunk = " ".join(words[start:start + max_words]).strip()
            if chunk:
                chunks.append(chunk)
            if start + max_words >= len(words):
                break
        return chunks

    def _try_load_vector_db(self) -> bool:
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer(EMBEDDING_MODEL)
            client = chromadb.PersistentClient(path=str(self.vector_dir))
            self._collection = client.get_or_create_collection(name=RAG_COLLECTION)

            existing = set(self._collection.get(include=[])["ids"])
            new_chunks = [chunk for chunk in self._chunks if chunk["id"] not in existing]
            if new_chunks:
                embeddings = self._embedder.encode(
                    [chunk["text"] for chunk in new_chunks],
                    normalize_embeddings=True,
                ).tolist()
                self._collection.add(
                    ids=[chunk["id"] for chunk in new_chunks],
                    documents=[chunk["text"] for chunk in new_chunks],
                    metadatas=[{"source": chunk["source"]} for chunk in new_chunks],
                    embeddings=embeddings,
                )
                print(f"[RAG] Added {len(new_chunks)} chunk(s) to ChromaDB")

            print(f"[RAG] Vector database ready: {self.vector_dir}")
            return True
        except Exception as e:
            print(f"[RAG] Vector DB unavailable, using TF-IDF fallback: {e}")
            self._embedder = None
            self._collection = None
            return False

    def _load_tfidf_index(self) -> None:
        if self._chunks:
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._matrix = self._vectorizer.fit_transform([c["text"] for c in self._chunks])
        else:
            self._vectorizer = None
            self._matrix = None

    def retrieve(self, query: str, top_k: int = RAG_TOP_K) -> list[RagMatch]:
        if not self._loaded:
            self._load_documents()
        if not query.strip() or not self._chunks:
            return []

        if self.mode == "vector_db":
            return self._retrieve_vector_db(query, top_k)
        return self._retrieve_tfidf(query, top_k)

    def _retrieve_vector_db(self, query: str, top_k: int) -> list[RagMatch]:
        if self._embedder is None or self._collection is None:
            return []

        query_embedding = self._embedder.encode([query], normalize_embeddings=True).tolist()[0]
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        matches: list[RagMatch] = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            score = max(0.0, 1.0 - float(distance))
            if score < RAG_MIN_SCORE:
                continue
            matches.append(RagMatch(
                source=str((metadata or {}).get("source", "vector_store")),
                score=round(score, 3),
                text=text,
            ))
        return matches

    def _retrieve_tfidf(self, query: str, top_k: int) -> list[RagMatch]:
        if self._vectorizer is None or self._matrix is None:
            return []

        query_vector = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self._matrix).flatten()
        ranked = scores.argsort()[::-1][:top_k]

        matches: list[RagMatch] = []
        for idx in ranked:
            score = float(scores[idx])
            if score < RAG_MIN_SCORE:
                continue
            chunk = self._chunks[int(idx)]
            matches.append(RagMatch(
                source=chunk["source"],
                score=round(score, 3),
                text=chunk["text"],
            ))
        return matches

    def build_context_block(self, query: str) -> tuple[str, list[dict[str, str | float]]]:
        matches = self.retrieve(query)
        if not matches:
            return "", []

        lines = [f"[RETRIEVED KNOWLEDGE - {self.mode.upper()}]"]
        payload = []
        for match in matches:
            lines.append(f"Source: {match.source} | score={match.score}")
            lines.append(match.text)
            payload.append({
                "source": match.source,
                "score": match.score,
                "text": match.text,
                "mode": self.mode,
            })
        lines.append("[RAG INSTRUCTION]")
        lines.append("Use retrieved knowledge when it is relevant. If it is not relevant, answer normally.")
        return "\n".join(lines), payload

    def reload(self) -> None:
        self._loaded = False
        self._load_documents()


rag_engine = LocalRagEngine()


def get_rag_context(query: str) -> tuple[str, list[dict[str, str | float]]]:
    return rag_engine.build_context_block(query)


def reload_rag_index() -> None:
    rag_engine.reload()
