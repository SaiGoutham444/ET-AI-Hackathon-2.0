from __future__ import annotations
import re
import time
from sqlalchemy.orm import Session
from ..services import vector_store, graph_store, llm, entity_extractor
from ..models import Asset, Incident, SOP, Regulation
from ..schemas import AskResponse, GraphEvidence


def _related_assets(query: str, db: Session) -> list[str]:
    ents = entity_extractor.extract(query)
    found = list(ents.get("assets", []))
    if found:
        return found
    asset_rows = db.query(Asset).all()
    out = []
    ql = query.lower()
    for a in asset_rows:
        if a.tag.lower() in ql or a.name.lower() in ql or a.asset_type.lower() in ql:
            out.append(a.tag)
    return out[:3]


def ask(
    query: str,
    top_k: int,
    db: Session,
    namespace: str | None = None,
    industry_ctx: dict | None = None,
) -> AskResponse:
    t0 = time.time()
    chunks = vector_store.query(query, top_k=top_k, namespace=namespace)
    related = _related_assets(query, db)

    graph_nodes: dict[str, dict] = {}
    graph_edges: list[dict] = []
    for tag in related:
        sub = graph_store.neighbors(tag, depth=2, namespace=namespace)
        for n in sub["nodes"]:
            graph_nodes[n["id"]] = n
        graph_edges.extend(sub["edges"])

    if not graph_nodes and chunks:
        for c in chunks:
            cents = entity_extractor.extract(c["doc"])
            for tag in cents.get("assets", [])[:2]:
                sub = graph_store.neighbors(tag, depth=1, namespace=namespace)
                for n in sub["nodes"]:
                    graph_nodes[n["id"]] = n
                graph_edges.extend(sub["edges"])

    evidence = {"nodes": list(graph_nodes.values()), "edges": graph_edges[:30]}

    answer, conf = llm.generate_answer(query, chunks, evidence, related, industry_ctx=industry_ctx)

    sources = []
    seen = set()
    for c in chunks:
        src = c["meta"].get("source", "")
        if src and src not in seen:
            seen.add(src)
            sources.append({"name": src, "type": c["meta"].get("doc_type", "Document"), "score": round(c.get("score", 0.0), 3)})

    latency = int((time.time() - t0) * 1000)
    return AskResponse(
        query=query,
        answer=answer,
        confidence=conf,
        sources=sources,
        retrieved_chunks=[
            {"text": c["doc"][:600], "source": c["meta"].get("source", ""), "score": round(c.get("score", 0.0), 3)}
            for c in chunks
        ],
        graph_evidence=GraphEvidence(**evidence),
        related_assets=related,
        latency_ms=latency,
    )
