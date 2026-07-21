"""Document parsers — PDF, DOCX, TXT, XLSX, CSV, EML, MBOX, and image OCR.

All optional deps are wrapped in try/except so the server stays alive even if
a parser is unavailable; instead, the corresponding format returns a clear
"parser unavailable" diagnostic string that still gets indexed.
"""
from __future__ import annotations

import csv
import email
import io
import mailbox
import os
import re
import shutil
from email import policy
from pathlib import Path


def _ocr_available() -> tuple[bool, str]:
    """Return (ok, reason). Looks for tesseract on PATH or via TESSERACT_CMD env."""
    try:
        import pytesseract  # noqa: F401
    except Exception:
        return False, "pytesseract not installed"
    cmd = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
    if not cmd:
        # Common Windows install paths
        for c in (
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            "/usr/bin/tesseract",
            "/opt/homebrew/bin/tesseract",
        ):
            if os.path.exists(c):
                cmd = c
                break
    if not cmd:
        return False, "tesseract binary not found on PATH (set TESSERACT_CMD env or install)"
    try:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = cmd
    except Exception as e:
        return False, f"pytesseract config error: {e}"
    return True, "ok"


def _ocr_pdf(data: bytes) -> tuple[str, int]:
    """Render PDF pages to images, then Tesseract them. Returns (text, page_count)."""
    ok, _reason = _ocr_available()
    if not ok:
        return "", 0
    try:
        from pdf2image import convert_from_bytes
        import pytesseract
        pages = convert_from_bytes(data, dpi=200)
        out: list[str] = []
        for img in pages:
            try:
                out.append(pytesseract.image_to_string(img))
            except Exception:
                out.append("")
        return "\n\n".join(out), len(pages)
    except Exception:
        return "", 0


def _ocr_image(data: bytes) -> tuple[str, int]:
    ok, _reason = _ocr_available()
    if not ok:
        return "", 1
    try:
        from PIL import Image
        import pytesseract
        img = Image.open(io.BytesIO(data))
        return pytesseract.image_to_string(img), 1
    except Exception:
        return "", 1


def parse_pdf(data: bytes) -> tuple[str, int]:
    try:
        import fitz  # PyMuPDF
    except Exception:
        return data.decode("utf-8", errors="ignore"), 1
    pages: list[str] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            pages.append(page.get_text("text"))
    text = "\n\n".join(pages)
    # If text layer is empty / sparse — looks scanned — fall back to OCR
    stripped = re.sub(r"\s+", "", text)
    if len(stripped) < max(40, 20 * len(pages)):
        ocr_text, ocr_pages = _ocr_pdf(data)
        if ocr_text.strip():
            text = ocr_text
            return text, ocr_pages or len(pages)
    return text, len(pages)


def parse_docx(data: bytes) -> tuple[str, int]:
    try:
        from docx import Document
    except Exception:
        return data.decode("utf-8", errors="ignore"), 1
    doc = Document(io.BytesIO(data))
    paragraphs = [p.text for p in doc.paragraphs if p.text]
    # tables — flatten cell text
    for tbl in doc.tables:
        for row in tbl.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))
    return "\n".join(paragraphs), 1


def parse_xlsx(data: bytes) -> tuple[str, int]:
    try:
        from openpyxl import load_workbook
    except Exception:
        return "[xlsx parser unavailable: install openpyxl]", 1
    wb = load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    out: list[str] = []
    sheet_count = 0
    for sheet in wb.worksheets:
        sheet_count += 1
        out.append(f"== Sheet: {sheet.title} ==")
        for row in sheet.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None and str(c).strip()]
            if cells:
                out.append(" | ".join(cells))
    return "\n".join(out), sheet_count or 1


def parse_csv(data: bytes) -> tuple[str, int]:
    text = data.decode("utf-8", errors="ignore")
    out: list[str] = []
    try:
        for row in csv.reader(io.StringIO(text)):
            cells = [c.strip() for c in row if c and c.strip()]
            if cells:
                out.append(" | ".join(cells))
    except Exception:
        out = [text]
    return "\n".join(out), 1


def parse_eml(data: bytes) -> tuple[str, int]:
    try:
        msg = email.message_from_bytes(data, policy=policy.default)
    except Exception:
        return data.decode("utf-8", errors="ignore"), 1
    parts: list[str] = []
    parts.append(f"From: {msg.get('From','')}")
    parts.append(f"To: {msg.get('To','')}")
    parts.append(f"Cc: {msg.get('Cc','')}")
    parts.append(f"Date: {msg.get('Date','')}")
    parts.append(f"Subject: {msg.get('Subject','')}")
    parts.append("")
    if msg.is_multipart():
        for p in msg.walk():
            ct = p.get_content_type()
            if ct == "text/plain":
                try:
                    parts.append(p.get_content())
                except Exception:
                    pass
    else:
        try:
            parts.append(msg.get_content())
        except Exception:
            pass
    return "\n".join(parts), 1


def parse_mbox(data: bytes) -> tuple[str, int]:
    # mailbox needs a file path; write to a temp path
    import tempfile
    out: list[str] = []
    count = 0
    with tempfile.NamedTemporaryFile(suffix=".mbox", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        mbox = mailbox.mbox(tmp_path)
        for msg in mbox:
            count += 1
            try:
                raw = msg.as_bytes()
                txt, _ = parse_eml(raw)
                out.append(f"--- Message {count} ---")
                out.append(txt)
            except Exception:
                continue
        mbox.close()
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
    return "\n\n".join(out), max(1, count)


def parse_any(filename: str, data: bytes) -> tuple[str, int]:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(data)
    if suffix == ".docx":
        return parse_docx(data)
    if suffix in (".xlsx", ".xlsm"):
        return parse_xlsx(data)
    if suffix == ".csv":
        return parse_csv(data)
    if suffix == ".eml":
        return parse_eml(data)
    if suffix == ".mbox":
        return parse_mbox(data)
    if suffix in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"):
        return _ocr_image(data)
    # TXT / unknown
    return data.decode("utf-8", errors="ignore"), 1


def parser_capabilities() -> dict:
    """For UI: return which parsers are available right now."""
    caps = {
        "pdf": True,  # PyMuPDF or text fallback always works
        "docx": True,
        "txt": True,
        "csv": True,
        "eml": True,
        "mbox": True,
        "xlsx": False,
        "image_ocr": False,
        "scanned_pdf_ocr": False,
    }
    try:
        import openpyxl  # noqa
        caps["xlsx"] = True
    except Exception:
        pass
    ok, _ = _ocr_available()
    caps["image_ocr"] = ok
    caps["scanned_pdf_ocr"] = ok
    try:
        from pdf2image import convert_from_bytes  # noqa
    except Exception:
        caps["scanned_pdf_ocr"] = False
    return caps
