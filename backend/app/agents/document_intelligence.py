from __future__ import annotations
import uuid
from pathlib import Path
from typing import Generator
from sqlalchemy.orm import Session
from ..config import settings
from ..services import pdf_parser, chunking, vector_store, entity_extractor, graph_store
from ..models import Document, Asset


def _save_raw(doc_id: int, filename: str, data: bytes) -> str:
    """Persist the raw upload so it can be re-served for citation viewing."""
    uploads = Path(settings.uploads_path)
    uploads.mkdir(parents=True, exist_ok=True)
    safe = Path(filename).name  # strip any path traversal attempts
    path = uploads / f"{doc_id}_{safe}"
    path.write_bytes(data)
    return str(path)


def ingest_document(
    filename: str, data: bytes, doc_type: str, db: Session,
    namespace: str | None = None,
) -> Document:
    """Non-streaming variant kept for back-compat with /upload endpoint."""
    for _ in ingest_document_streaming(filename, data, doc_type, db, namespace=namespace):
        pass
    # The generator side-effects the DB; fetch the newest doc by filename to return it
    return db.query(Document).filter(Document.filename == filename).order_by(Document.uploaded_at.desc()).first()


def ingest_document_streaming(
    filename: str, data: bytes, doc_type: str, db: Session,
    namespace: str | None = None,
) -> Generator[dict, None, None]:
    """Yield {stage, message, progress} dicts as ingestion progresses; final
    event has type='complete' with the new Document row's id."""

    yield {"type": "stage", "stage": "parse", "progress": 0.10,
           "message": f"Parsing {filename}..."}
    text, pages = pdf_parser.parse_any(filename, data)

    yield {"type": "stage", "stage": "chunk", "progress": 0.30,
           "message": f"Chunking {pages} pages of text..."}
    chunks = chunking.chunk_text(text)

    yield {"type": "stage", "stage": "entities", "progress": 0.50,
           "message": "Extracting equipment tags, incidents, SOPs, regulations..."}
    entities = entity_extractor.extract(text)
    entity_total = sum(len(v) for v in entities.values())

    yield {"type": "stage", "stage": "persist", "progress": 0.62,
           "message": "Saving document record to SQLite..."}
    doc = Document(
        filename=filename,
        doc_type=doc_type or "Document",
        page_count=pages,
        chunk_count=len(chunks),
        entities=entities,
        status="Processed",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    _save_raw(doc.id, filename, data)

    yield {"type": "stage", "stage": "embed", "progress": 0.78,
           "message": f"Embedding {len(chunks)} chunks into vector store..."}
    ids: list[str] = []
    metas: list[dict] = []
    docs_list: list[str] = []
    for idx, ch in enumerate(chunks):
        ids.append(f"doc-{doc.id}-{idx}-{uuid.uuid4().hex[:6]}")
        metas.append({
            "doc_id": doc.id,
            "source": filename,
            "doc_type": doc.doc_type,
            "chunk_index": idx,
        })
        docs_list.append(ch)
    if ids:
        vector_store.add(ids, docs_list, metas, namespace=namespace)

    yield {"type": "stage", "stage": "graph", "progress": 0.92,
           "message": "Linking document into the knowledge graph..."}
    doc_node = f"DOC:{doc.id}"
    graph_store.add_node(doc_node, type="Document", label=filename, doc_type=doc.doc_type, namespace=namespace)
    edges_added = 0
    for tag in entities.get("assets", []):
        if db.query(Asset).filter(Asset.tag == tag).first():
            graph_store.add_node(tag, type="Asset", label=tag, namespace=namespace)
            graph_store.add_edge(doc_node, tag, "REFERENCES", namespace=namespace)
            edges_added += 1
    for inc in entities.get("incidents", []):
        graph_store.add_node(inc, type="Incident", label=inc, namespace=namespace)
        graph_store.add_edge(doc_node, inc, "REPORTS", namespace=namespace)
        edges_added += 1
    for sop in entities.get("sops", []):
        graph_store.add_node(sop, type="SOP", label=sop, namespace=namespace)
        graph_store.add_edge(doc_node, sop, "DEFINES", namespace=namespace)
        edges_added += 1
    for reg in entities.get("regulations", []):
        graph_store.add_node(reg, type="Regulation", label=reg, namespace=namespace)
        graph_store.add_edge(doc_node, reg, "CITES", namespace=namespace)
        edges_added += 1

    yield {
        "type": "complete",
        "progress": 1.0,
        "message": f"Ingested {filename}: {len(chunks)} chunks · {entity_total} entities · {edges_added} graph edges",
        "doc": {
            "id": doc.id,
            "filename": doc.filename,
            "doc_type": doc.doc_type,
            "page_count": doc.page_count,
            "chunk_count": doc.chunk_count,
            "entities": entities,
            "status": doc.status,
            "uploaded_at": doc.uploaded_at.isoformat(),
        },
    }
