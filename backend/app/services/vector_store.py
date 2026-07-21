"""Vector store with tenant namespacing.

Each namespace gets its own ChromaDB collection (or its own in-memory list
if Chroma is unavailable). `namespace=None` selects the legacy global
"industrial_docs" collection so existing single-tenant code keeps working
without changes."""
from __future__ import annotations
import math
import re
from typing import List, Dict, Any, Optional
from ..config import settings
from . import embeddings

DEFAULT_NAMESPACE = "industrial_docs"

_client = None
_collections: dict[str, Any] = {}            # namespace -> chroma collection
_memory_stores: dict[str, list[dict]] = {}   # namespace -> list of records


def _resolve(namespace: Optional[str]) -> str:
    return namespace or DEFAULT_NAMESPACE


def _chroma_client():
    global _client
    if _client is not None:
        return _client
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        _client = chromadb.PersistentClient(
            path=settings.chroma_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        return _client
    except Exception:
        _client = "memory"
        return _client


def _collection_for(namespace: Optional[str]):
    ns = _resolve(namespace)
    if ns in _collections:
        return _collections[ns]
    client = _chroma_client()
    if client == "memory":
        _collections[ns] = "memory"
        _memory_stores.setdefault(ns, [])
        return "memory"
    try:
        col = client.get_or_create_collection(
            name=ns,
            metadata={"hnsw:space": "cosine"},
        )
        _collections[ns] = col
        return col
    except Exception:
        _collections[ns] = "memory"
        _memory_stores.setdefault(ns, [])
        return "memory"


_STOP = {
    "the","a","an","is","are","was","were","be","of","to","in","on","at","for","with","by","from",
    "as","that","this","it","and","or","but","if","not","do","does","did","what","why","how","when",
    "where","which","who","whose","can","could","should","would","will","i","we","you","they","my",
    "our","your","their","them","me","us","about","over","under","into","up","down","out","off","any",
    "all","show","tell","give","find","list",
}


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-_]+", (text or "").lower()) if t not in _STOP and len(t) > 2]


def add(ids: List[str], docs: List[str], metadatas: List[Dict[str, Any]],
        namespace: Optional[str] = None) -> None:
    col = _collection_for(namespace)
    vecs = embeddings.embed(docs)
    ns = _resolve(namespace)
    if col == "memory":
        store = _memory_stores.setdefault(ns, [])
        for i, d, m, v in zip(ids, docs, metadatas, vecs):
            store.append({"id": i, "doc": d, "meta": m, "vec": v, "tokens": set(_tokens(d))})
        return
    col.upsert(ids=ids, documents=docs, metadatas=metadatas, embeddings=vecs)


def _hybrid_score(qv: list[float], q_tokens: set[str], rec: dict) -> float:
    cosine = sum(a * b for a, b in zip(qv, rec["vec"]))
    if not q_tokens:
        return cosine
    doc_tokens = rec.get("tokens") or set()
    inter = len(q_tokens & doc_tokens)
    union = len(q_tokens | doc_tokens) or 1
    jaccard = inter / union
    coverage = inter / max(1, len(q_tokens))
    return 0.35 * cosine + 0.45 * coverage + 0.20 * jaccard


def query(text: str, top_k: int = 5, where: Dict[str, Any] | None = None,
          namespace: Optional[str] = None) -> List[Dict[str, Any]]:
    col = _collection_for(namespace)
    qv = embeddings.embed_one(text)
    q_tokens = set(_tokens(text))
    ns = _resolve(namespace)
    if col == "memory":
        store = _memory_stores.get(ns, [])
        scored = []
        for r in store:
            if where and not all(r["meta"].get(k) == v for k, v in where.items()):
                continue
            s = _hybrid_score(qv, q_tokens, r)
            scored.append((s, r))
        scored.sort(key=lambda x: -x[0])
        return [
            {"id": r["id"], "doc": r["doc"], "meta": r["meta"], "score": float(max(0.0, min(1.0, s)))}
            for s, r in scored[:top_k]
        ]
    res = col.query(query_embeddings=[qv], n_results=top_k, where=where or None)
    out = []
    if res and res.get("ids") and res["ids"][0]:
        for i, _id in enumerate(res["ids"][0]):
            out.append({
                "id": _id,
                "doc": res["documents"][0][i],
                "meta": res["metadatas"][0][i],
                "score": float(1.0 - res["distances"][0][i]) if res.get("distances") else 0.0,
            })
    return out


def count(namespace: Optional[str] = None) -> int:
    col = _collection_for(namespace)
    ns = _resolve(namespace)
    if col == "memory":
        return len(_memory_stores.get(ns, []))
    try:
        return col.count()
    except Exception:
        return 0


def list_namespaces() -> list[dict]:
    """For platform admin view: every active collection + its size."""
    out = []
    seen = set()
    for ns in list(_collections.keys()) + list(_memory_stores.keys()):
        if ns in seen:
            continue
        seen.add(ns)
        out.append({"namespace": ns, "count": count(ns)})
    return out


def reset(namespace: Optional[str] = None) -> None:
    ns = _resolve(namespace)
    _memory_stores[ns] = []
    if ns in _collections and _collections[ns] != "memory":
        client = _chroma_client()
        if client != "memory":
            try:
                client.delete_collection(ns)
            except Exception:
                pass
        del _collections[ns]


# ── Legacy compatibility shim ─────────────────────────────────────────
# The old code paths reference _memory_store (singular). Keep a view of
# the default namespace's list under that name for any leftover imports.
_memory_store = _memory_stores.setdefault(DEFAULT_NAMESPACE, [])
