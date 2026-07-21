from __future__ import annotations
import asyncio
import json
import re
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db, SessionLocal
from ..models import Document
from ..schemas import DocumentOut
from ..agents import document_intelligence
from ..services import pdf_parser, vector_store
from ..services.auth import get_current_user_optional, TenantContext, decode_token, context_from_payload
from ..services.tenant_namespace import vector_ns

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("/capabilities")
def capabilities():
    return pdf_parser.parser_capabilities()


@router.post("/upload", response_model=DocumentOut)
async def upload(
    file: UploadFile = File(...),
    doc_type: str = Form("Document"),
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty file")
    doc = document_intelligence.ingest_document(
        file.filename, data, doc_type, db, namespace=vector_ns(tenant)
    )
    return doc


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@router.post("/upload-stream")
async def upload_stream(
    file: UploadFile = File(...),
    doc_type: str = Form("Document"),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    """Server-Sent Events upload — emits per-stage progress as ingestion runs.

    Reasons this is its own endpoint (not a flag on /upload):
      * the response content-type changes (text/event-stream vs json)
      * the body can't be a typed response_model (it's a stream of mixed events)
    """
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty file")
    filename = file.filename or "upload.bin"
    namespace = vector_ns(tenant)

    async def gen():
        # Each progress event is a JSON object encoded as SSE
        # Run the synchronous ingest generator in a worker thread so we don't
        # block the event loop while parsing / embedding.
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()
        sentinel = object()

        def runner():
            db: Session = SessionLocal()
            try:
                for event in document_intelligence.ingest_document_streaming(
                    filename, data, doc_type, db, namespace=namespace
                ):
                    asyncio.run_coroutine_threadsafe(queue.put(event), loop)
            except Exception as e:
                asyncio.run_coroutine_threadsafe(
                    queue.put({"type": "error", "message": str(e)}), loop
                )
            finally:
                db.close()
                asyncio.run_coroutine_threadsafe(queue.put(sentinel), loop)

        # Kick off the thread
        loop.run_in_executor(None, runner)

        # First event — let the UI render the stage tracker immediately
        yield _sse({"type": "stage", "stage": "start", "progress": 0.0, "message": f"Receiving {filename}..."})

        while True:
            ev = await queue.get()
            if ev is sentinel:
                break
            yield _sse(ev)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable proxy buffering
            "Connection": "keep-alive",
        },
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.uploaded_at.desc()).all()


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    d = db.query(Document).filter(Document.id == doc_id).first()
    if not d:
        raise HTTPException(404, "Not found")
    return d


@router.get("/{doc_id}/chunks")
def list_chunks(
    doc_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    """Return chunks for a document so the citation drawer can show the text."""
    d = db.query(Document).filter(Document.id == doc_id).first()
    if not d:
        raise HTTPException(404, "Document not found")
    # Walk this tenant's in-memory namespace directly — query() can't return
    # every chunk for a doc, and ChromaDB caps results.
    from ..services.vector_store import _memory_stores
    ns = vector_ns(tenant)
    matching = [
        r for r in _memory_stores.get(ns, [])
        if r["meta"].get("doc_id") == d.id or r["meta"].get("source") == d.filename
    ]
    chunks = sorted(
        ({"chunk_index": r["meta"].get("chunk_index", 0), "text": r["doc"], "source": r["meta"].get("source", "")} for r in matching),
        key=lambda c: c["chunk_index"],
    )
    return {"document": d.filename, "doc_type": d.doc_type, "chunks": chunks, "total": len(chunks)}


@router.get("/by-filename/{filename}/chunks")
def list_chunks_by_filename(
    filename: str,
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    """Citation drawer hits this when only the filename is known (no DB id)."""
    hits = vector_store.query(filename, top_k=200, where={"source": filename}, namespace=vector_ns(tenant))
    chunks = sorted(
        ({"chunk_index": h["meta"].get("chunk_index", 0), "text": h["doc"], "source": h["meta"].get("source", "")} for h in hits),
        key=lambda c: c["chunk_index"],
    )
    return {"document": filename, "chunks": chunks}


@router.get("/{doc_id}/download")
def download_document(doc_id: int, db: Session = Depends(get_db)):
    """Stream the original uploaded file back to the browser for citation viewing."""
    d = db.query(Document).filter(Document.id == doc_id).first()
    if not d:
        raise HTTPException(404, "Document not found")
    safe = Path(d.filename).name
    candidate = Path(settings.uploads_path) / f"{doc_id}_{safe}"
    if not candidate.exists():
        # Fall back: maybe stored without the id prefix (seeded files)
        legacy = Path(settings.uploads_path) / safe
        if legacy.exists():
            candidate = legacy
        else:
            raise HTTPException(404, f"Raw file not on disk: {candidate}")
    suffix = candidate.suffix.lower()
    media = {
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }.get(suffix, "application/octet-stream")
    return FileResponse(str(candidate), media_type=media, filename=safe)
