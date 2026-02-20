import numpy as np
from typing import List, Optional
from dataclasses import dataclass, field
import uuid


@dataclass
class VectorEntry:
    id: str
    text: str
    embedding: List[float]
    session_id: str
    doc_type: str  # 'resume' or 'job_description'
    chunk_index: int
    section: str = "general"


class InMemoryVectorStore:
    def __init__(self):
        self._store: dict[str, List[VectorEntry]] = {}

    def upsert(self, session_id: str, entries: List[VectorEntry]):
        existing = self._store.get(session_id, [])
        doc_type = entries[0].doc_type if entries else None
        filtered = [e for e in existing if e.doc_type != doc_type]
        self._store[session_id] = filtered + entries

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        a_arr = np.array(a)
        b_arr = np.array(b)
        denom = np.linalg.norm(a_arr) * np.linalg.norm(b_arr)
        if denom == 0:
            return 0.0
        return float(np.dot(a_arr, b_arr) / denom)

    def query(
        self,
        session_id: str,
        query_embedding: List[float],
        top_k: int = 5,
        filter_type: Optional[str] = None,
    ) -> List[VectorEntry]:
        entries = self._store.get(session_id, [])
        if filter_type:
            entries = [e for e in entries if e.doc_type == filter_type]
        scored = sorted(
            entries,
            key=lambda e: self._cosine_similarity(query_embedding, e.embedding),
            reverse=True,
        )
        return scored[:top_k]

    def get_all(self, session_id: str, doc_type: Optional[str] = None) -> List[VectorEntry]:
        entries = self._store.get(session_id, [])
        if doc_type:
            return [e for e in entries if e.doc_type == doc_type]
        return entries

    def has_session(self, session_id: str) -> bool:
        return session_id in self._store and len(self._store[session_id]) > 0

    def clear(self, session_id: str):
        self._store.pop(session_id, None)


# Singleton
vector_store = InMemoryVectorStore()
