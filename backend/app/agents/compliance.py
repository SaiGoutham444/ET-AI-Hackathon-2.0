from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..models import Regulation, Incident, Asset
from ..schemas import ComplianceReport


BODY_LABELS = {
    "OISD": "Oil Industry Safety Directorate",
    "FACTORYACT": "Factory Act 1948",
    "PESO": "Petroleum & Explosives Safety Org",
}


def report(body: str, db: Session, org_id: int = 1, plant_id: int = 1) -> ComplianceReport:
    body_norm = body.upper().replace(" ", "").replace("-", "")
    base_q = db.query(Regulation).filter(Regulation.org_id == org_id, Regulation.plant_id == plant_id)
    # Match by exact body OR by normalized body (handles "EU-GMP" stored vs "EUGMP" requested)
    norm_expr = func.upper(func.replace(func.replace(Regulation.body, "-", ""), " ", ""))
    regs = base_q.filter((Regulation.body == body_norm) | (norm_expr == body_norm)).all()
    if not regs:
        regs = base_q.all()
        regs = [r for r in regs if r.body.upper().startswith(body_norm[:5])]

    if not regs:
        return ComplianceReport(body=body, overall_score=0.0, items=[], gaps=[f"No regulations indexed for {body}"], recommendations=[])

    items = []
    gaps = []
    for r in regs:
        status = "Compliant" if r.compliance_score >= 85 else ("Partial" if r.compliance_score >= 60 else "Gap")
        items.append({
            "code": r.code,
            "title": r.title,
            "score": r.compliance_score,
            "status": status,
            "summary": r.summary,
        })
        if status != "Compliant":
            gaps.append(f"{r.code}: {r.title} — {status} ({r.compliance_score:.0f}/100)")

    overall = sum(r.compliance_score for r in regs) / len(regs)

    recs = []
    if overall < 90:
        recs.append("Close highest-impact gap first (sorted by score below 60)")
    if any("OISD" in g for g in gaps):
        recs.append("Update OISD audit evidence; attach latest inspection PDFs")
    if any("FACTORY" in g.upper() for g in gaps):
        recs.append("Refresh Factory Act compliance register and safety committee minutes")
    if any("PESO" in g for g in gaps):
        recs.append("Re-validate PESO license storage capacity and grounding logs")
    if not recs:
        recs.append("Maintain current audit cadence; queue quarterly internal audit")

    return ComplianceReport(body=BODY_LABELS.get(body_norm, body), overall_score=round(overall, 1), items=items, gaps=gaps, recommendations=recs)


def all_bodies(db: Session, org_id: int = 1, plant_id: int = 1) -> list[ComplianceReport]:
    # Bodies present in the tenant's regulations table (no hardcoded refinery set)
    rows = (
        db.query(Regulation.body)
          .filter(Regulation.org_id == org_id, Regulation.plant_id == plant_id)
          .distinct()
          .all()
    )
    bodies = [r[0] for r in rows] or ["OISD", "FACTORYACT", "PESO"]
    return [report(b, db, org_id=org_id, plant_id=plant_id) for b in bodies]
