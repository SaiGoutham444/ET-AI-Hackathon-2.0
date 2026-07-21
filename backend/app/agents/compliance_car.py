"""Corrective Action Record (CAR) generator.

Given a regulation code (e.g. OISD-178), produce a structured CAR JSON object —
suitable for being routed into a CMMS or shared with auditors. Falls back to a
deterministic template if Ollama is unavailable."""
from __future__ import annotations
import json
import re
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..models import Regulation, Incident
from ..services import llm, vector_store


def _next_car_number() -> str:
    now = datetime.utcnow()
    return f"CAR-{now.year}-{now.timestamp().__int__() % 10000:04d}"


def _llm_car(reg: Regulation, related_chunks: list[dict], industry_ctx: dict | None = None) -> dict | None:
    context = "\n---\n".join(
        f"Source: {c['meta'].get('source','doc')}\n{c['doc'][:600]}"
        for c in related_chunks[:4]
    )
    ind_name = (industry_ctx or {}).get("industry_name") or "industrial"
    regulator = (industry_ctx or {}).get("primary_regulator") or reg.body
    prompt = (
        f"You are a compliance auditor for a {ind_name} plant.\n"
        f"Primary regulator: {regulator}. "
        f"Generate a Corrective Action Record (CAR) for this regulation gap.\n\n"
        f"REGULATION: {reg.code} ({reg.body})\n"
        f"TITLE: {reg.title}\n"
        f"SUMMARY: {reg.summary}\n"
        f"CURRENT COMPLIANCE SCORE: {reg.compliance_score:.0f}/100\n\n"
        f"PLANT EVIDENCE:\n{context}\n\n"
        f"Return ONLY a JSON object with these exact keys:\n"
        f"  car_number, title, problem_statement, root_cause, "
        f"  corrective_actions (list of {{step,action,responsible_role,timeline_days}}), "
        f"  verification_method, target_completion_date (YYYY-MM-DD), "
        f"  regulation_reference, priority (Critical|High|Medium|Low)."
    )
    system = llm._industry_system(industry_ctx) if industry_ctx else \
        "You are a precise compliance analyst. Return ONLY valid JSON, no commentary."
    out = llm._try_ollama(prompt, system, temperature=0.2)
    if not out:
        return None
    # Strip fenced JSON if present
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", out).strip()
    m = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _template_car(reg: Regulation) -> dict:
    score = reg.compliance_score
    severity = "Critical" if score < 60 else ("High" if score < 80 else "Medium")
    days = 30 if severity == "Critical" else (60 if severity == "High" else 90)
    return {
        "car_number": _next_car_number(),
        "title": f"Close compliance gap on {reg.code} — {reg.title}",
        "problem_statement": (
            f"Plant scored {score:.0f}/100 against {reg.code} ({reg.body}). "
            f"Evidence indicates partial conformance — audit register and supporting "
            f"documentation must be updated to fully satisfy: {reg.summary}"
        ),
        "root_cause": (
            "Audit evidence trail is incomplete; updates to procedures and supporting "
            "records have not been propagated into the central register."
        ),
        "corrective_actions": [
            {"step": 1, "action": f"Re-audit current procedures against {reg.code} clause-by-clause",
             "responsible_role": "HSE Manager", "timeline_days": min(7, days)},
            {"step": 2, "action": "Update SOPs and inspection register with latest evidence",
             "responsible_role": "Reliability Lead", "timeline_days": min(14, days)},
            {"step": 3, "action": "Re-train shift engineers on the updated escalation path",
             "responsible_role": "Training Lead", "timeline_days": min(21, days)},
            {"step": 4, "action": "Internal verification audit and sign-off",
             "responsible_role": "Plant Manager", "timeline_days": days},
        ],
        "verification_method": (
            "Closed-loop verification: internal audit of 5 randomly selected work-orders "
            f"and inspection records post-completion. All must demonstrate conformance to {reg.code}."
        ),
        "target_completion_date": (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d"),
        "regulation_reference": f"{reg.code} ({reg.body}) — {reg.title}",
        "priority": severity,
    }


def generate_car(
    regulation_code: str, db: Session,
    org_id: int = 1, plant_id: int = 1,
    industry_ctx: dict | None = None,
) -> dict:
    reg = (
        db.query(Regulation)
          .filter(Regulation.org_id == org_id, Regulation.plant_id == plant_id,
                  Regulation.code == regulation_code)
          .first()
    )
    if not reg:
        return {"error": f"Regulation {regulation_code} not found"}

    # Pull plant evidence for the LLM (and as supporting docs in the response)
    tenant_ns = f"tenant_{org_id}_{plant_id}"
    related = vector_store.query(f"{reg.code} {reg.title} {reg.summary}", top_k=4, namespace=tenant_ns)

    car = _llm_car(reg, related, industry_ctx=industry_ctx)
    if not car:
        car = _template_car(reg)
    # Normalize required fields if LLM omitted some
    car.setdefault("car_number", _next_car_number())
    car.setdefault("regulation_reference", f"{reg.code} ({reg.body})")
    car.setdefault("priority", "High")
    car.setdefault("target_completion_date", (datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d"))
    car.setdefault("corrective_actions", [])
    car["supporting_documents"] = sorted({h["meta"].get("source", "") for h in related if h["meta"].get("source")})
    car["regulation"] = {
        "code": reg.code,
        "body": reg.body,
        "title": reg.title,
        "compliance_score": reg.compliance_score,
    }
    return car
