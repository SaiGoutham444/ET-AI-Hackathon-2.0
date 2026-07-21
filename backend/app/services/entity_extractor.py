from __future__ import annotations
import re
from typing import Any

_TAG_RE = re.compile(r"\b([PVMCEHRSTBKD]X?)[-\s]?(\d{2,4})\b")
_INCIDENT_RE = re.compile(r"\b(INC|INCIDENT)[-\s]?(\d{3,6})\b", re.IGNORECASE)
_SOP_RE = re.compile(r"\b(SOP|PROC)[-\s]?([A-Z][A-Z0-9]*-\d{2,}(?:-\d+)?|\d{3,})\b", re.IGNORECASE)
_WO_RE_SIMPLE = re.compile(r"\b(WO)[-\s]?(\d{3,6})\b", re.IGNORECASE)
_REG_RE = re.compile(r"\b(OISD|PESO|FACTORY[\s-]?ACT)[-\s]?(?:STD-?)?(\d{1,4})\b", re.IGNORECASE)
_PERSON_RE = re.compile(r"\b(?:Eng|Engineer|Mr|Ms|Dr)\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b")
_DATE_RE = re.compile(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b")


def normalize_asset(prefix: str, num: str) -> str:
    return f"{prefix.upper()}{num}"


def extract(text: str) -> dict[str, list[str]]:
    text = text or ""
    out: dict[str, list[str]] = {
        "assets": [],
        "incidents": [],
        "sops": [],
        "work_orders": [],
        "regulations": [],
        "people": [],
        "dates": [],
    }
    seen: dict[str, set[str]] = {k: set() for k in out}

    for m in _TAG_RE.finditer(text):
        tag = normalize_asset(m.group(1), m.group(2))
        if tag not in seen["assets"]:
            seen["assets"].add(tag)
            out["assets"].append(tag)

    for m in _INCIDENT_RE.finditer(text):
        inc = f"INC-{m.group(2)}"
        if inc not in seen["incidents"]:
            seen["incidents"].add(inc)
            out["incidents"].append(inc)

    for m in _SOP_RE.finditer(text):
        sop = f"SOP-{m.group(2).upper()}"
        if sop not in seen["sops"]:
            seen["sops"].add(sop)
            out["sops"].append(sop)

    for m in _WO_RE_SIMPLE.finditer(text):
        wo = f"WO-{m.group(2)}"
        if wo not in seen["work_orders"]:
            seen["work_orders"].add(wo)
            out["work_orders"].append(wo)

    for m in _REG_RE.finditer(text):
        body = m.group(1).upper().replace(" ", "").replace("-", "")
        reg = f"{body}-{m.group(2)}"
        if reg not in seen["regulations"]:
            seen["regulations"].add(reg)
            out["regulations"].append(reg)

    for m in _PERSON_RE.finditer(text):
        person = m.group(1).strip()
        if person not in seen["people"]:
            seen["people"].add(person)
            out["people"].append(person)

    for m in _DATE_RE.finditer(text):
        d = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        if d not in seen["dates"]:
            seen["dates"].add(d)
            out["dates"].append(d)

    return out


def extract_summary(text: str) -> dict[str, Any]:
    ents = extract(text)
    total = sum(len(v) for v in ents.values())
    return {"entities": ents, "total": total}
