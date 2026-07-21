"""Tenant-scoped export endpoints — CSV bulk exports and CAR PDF.

Every export goes through the tenant scope helper so a signed-in refinery
admin can only download refinery rows. Anonymous callers still hit the
default OMEGA REFINERY tenant, matching the read-side contract."""
from __future__ import annotations
import csv
import io
from datetime import datetime
from typing import Iterable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Asset, AuditLog, Incident, Regulation, SOP, WorkOrder
from ..agents import compliance_car
from ..services.auth import get_current_user_optional, TenantContext
from ..services.industry_ctx import build_ctx as build_industry_ctx
from ..services.tenant_query import scope, tenant_ids

router = APIRouter(prefix="/api/exports", tags=["exports"])


def _csv_response(rows: list[dict], filename: str) -> StreamingResponse:
    """Stream a CSV built from a list of homogeneous dict rows."""
    buf = io.StringIO()
    if not rows:
        buf.write("")
    else:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _iso(dt) -> str:
    return dt.isoformat() if dt else ""


# ── CSV: assets ────────────────────────────────────────────────────

@router.get("/assets.csv")
def export_assets_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = scope(db.query(Asset), Asset, tenant).order_by(Asset.tag).all()
    out = [{
        "tag": a.tag, "name": a.name, "asset_type": a.asset_type,
        "location": a.location, "criticality": a.criticality,
        "health_score": a.health_score, "failure_risk": a.failure_risk,
        "rul_days": a.rul_days, "status": a.status,
        "risk_level": _risk_bucket(a.failure_risk),
    } for a in rows]
    return _csv_response(out, f"kognos-assets-{_stamp()}.csv")


def _risk_bucket(risk: float | None) -> str:
    if risk is None: return ""
    if risk >= 0.55: return "Critical"
    if risk >= 0.35: return "High"
    if risk >= 0.2:  return "Medium"
    return "Low"


# ── CSV: incidents ─────────────────────────────────────────────────

@router.get("/incidents.csv")
def export_incidents_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = (
        scope(db.query(Incident), Incident, tenant)
        .order_by(Incident.occurred_at.desc()).all()
    )
    out = [{
        "incident_id": i.incident_id, "title": i.title,
        "asset_tag": i.asset_tag, "severity": i.severity,
        "occurred_at": _iso(i.occurred_at),
        "root_cause": i.root_cause or "",
        "capa": i.capa or "",
        "status": i.status,
    } for i in rows]
    return _csv_response(out, f"kognos-incidents-{_stamp()}.csv")


# ── CSV: compliance ───────────────────────────────────────────────

@router.get("/compliance.csv")
def export_compliance_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = scope(db.query(Regulation), Regulation, tenant).order_by(Regulation.body, Regulation.code).all()
    out = [{
        "body": r.body, "code": r.code, "title": r.title,
        "compliance_score": r.compliance_score,
        "status": _score_status(r.compliance_score),
        "summary": r.summary,
    } for r in rows]
    return _csv_response(out, f"kognos-compliance-{_stamp()}.csv")


def _score_status(score: float) -> str:
    if score >= 90: return "Compliant"
    if score >= 75: return "Minor Gap"
    if score >= 60: return "Major Gap"
    return "Critical Gap"


# ── CSV: work orders ──────────────────────────────────────────────

@router.get("/work-orders.csv")
def export_work_orders_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = scope(db.query(WorkOrder), WorkOrder, tenant).order_by(WorkOrder.scheduled_for).all()
    out = [{
        "wo_id": w.wo_id, "asset_tag": w.asset_tag,
        "description": w.description, "priority": w.priority,
        "status": w.status,
        "scheduled_for": _iso(w.scheduled_for),
    } for w in rows]
    return _csv_response(out, f"kognos-workorders-{_stamp()}.csv")


# ── CSV: SOPs ──────────────────────────────────────────────────────

@router.get("/sops.csv")
def export_sops_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = scope(db.query(SOP), SOP, tenant).order_by(SOP.sop_id).all()
    out = [{
        "sop_id": s.sop_id, "title": s.title,
        "asset_type": s.asset_type, "version": s.version,
    } for s in rows]
    return _csv_response(out, f"kognos-sops-{_stamp()}.csv")


# ── CSV: audit log (admin-only in effect — router allows anon read
#     for the default tenant so demo mode isn't broken) ────────────

@router.get("/audit-log.csv")
def export_audit_log_csv(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
    limit: int = 1000,
):
    limit = max(1, min(5000, int(limit)))
    org_id, _ = tenant_ids(tenant)
    rows = (
        db.query(AuditLog)
          .filter(AuditLog.org_id == org_id)
          .order_by(AuditLog.id.desc())
          .limit(limit)
          .all()
    )
    out = [{
        "id": r.id, "at": _iso(r.created_at), "user_id": r.user_id or "",
        "action": r.action, "resource_type": r.resource_type or "",
        "resource_id": r.resource_id or "",
        "success": r.success,
        "meta": (str(r.meta) if r.meta else ""),
    } for r in rows]
    return _csv_response(out, f"kognos-audit-{_stamp()}.csv")


# ── PDF: single Corrective Action Record ──────────────────────────

@router.get("/car/{regulation_code}.pdf")
def export_car_pdf(
    regulation_code: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    """Generate the CAR (industry-aware, same code path as the JSON endpoint)
    and render it as a formatted PDF suitable for handing to an auditor."""
    org_id, plant_id = tenant_ids(tenant)
    car = compliance_car.generate_car(
        regulation_code, db, org_id=org_id, plant_id=plant_id,
        industry_ctx=build_industry_ctx(tenant),
    )
    if "error" in car:
        raise HTTPException(404, car["error"])

    pdf_bytes = _render_car_pdf(car, tenant)
    filename = f"CAR-{regulation_code.replace('/', '-')}-{_stamp()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _render_car_pdf(car: dict, tenant: TenantContext | None) -> bytes:
    """Deferred reportlab import — otherwise every startup pays for it."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=f"Corrective Action Record — {car.get('car_number','CAR')}",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Section",
        parent=styles["Heading2"], textColor=colors.HexColor("#0f172a"),
        spaceBefore=12, spaceAfter=6, fontSize=12,
    ))
    styles.add(ParagraphStyle(
        name="Body",
        parent=styles["BodyText"], fontSize=10, leading=14,
    ))
    story = []

    org_name = tenant.org_name if tenant else "OMEGA REFINERY"
    plant_name = tenant.plant_name if tenant else "Default Plant"
    industry = tenant.industry_id if tenant else "refinery"

    priority_color = {
        "Critical": colors.HexColor("#dc2626"),
        "High":     colors.HexColor("#f97316"),
        "Medium":   colors.HexColor("#f59e0b"),
        "Low":      colors.HexColor("#059669"),
    }.get(car.get("priority", "High"), colors.HexColor("#0f172a"))

    story.append(Paragraph(
        f"<b>Corrective Action Record</b> · {car.get('car_number','')}",
        ParagraphStyle("Title", parent=styles["Title"], fontSize=16,
                       textColor=colors.HexColor("#0f172a")),
    ))
    story.append(Paragraph(
        f"{org_name} — {plant_name} · Industry: {industry}",
        styles["Body"],
    ))
    story.append(Spacer(1, 6))

    header = [[
        Paragraph(f"<b>Regulation</b><br/>{car['regulation']['code']} ({car['regulation']['body']})", styles["Body"]),
        Paragraph(f"<b>Priority</b><br/><font color='{priority_color.hexval()}'>{car.get('priority','')}</font>", styles["Body"]),
        Paragraph(f"<b>Target close</b><br/>{car.get('target_completion_date','')}", styles["Body"]),
        Paragraph(f"<b>Compliance</b><br/>{car['regulation']['compliance_score']:.0f}/100", styles["Body"]),
    ]]
    t = Table(header, colWidths=[55*mm, 40*mm, 40*mm, 40*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)

    story.append(Paragraph("Title", styles["Section"]))
    story.append(Paragraph(car.get("title", ""), styles["Body"]))

    story.append(Paragraph("Problem Statement", styles["Section"]))
    story.append(Paragraph(car.get("problem_statement", ""), styles["Body"]))

    story.append(Paragraph("Root Cause", styles["Section"]))
    story.append(Paragraph(car.get("root_cause", ""), styles["Body"]))

    story.append(Paragraph("Corrective Actions", styles["Section"]))
    actions = car.get("corrective_actions") or []
    if actions:
        data = [["#", "Action", "Responsible", "Days"]]
        for a in actions:
            data.append([
                str(a.get("step", "")),
                Paragraph(str(a.get("action", "")), styles["Body"]),
                str(a.get("responsible_role", "")),
                str(a.get("timeline_days", "")),
            ])
        at = Table(data, colWidths=[10*mm, 100*mm, 40*mm, 15*mm])
        at.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(at)

    story.append(Paragraph("Verification Method", styles["Section"]))
    story.append(Paragraph(car.get("verification_method", ""), styles["Body"]))

    supporting = car.get("supporting_documents") or []
    if supporting:
        story.append(Paragraph("Supporting Documents", styles["Section"]))
        for s in supporting:
            story.append(Paragraph(f"• {s}", styles["Body"]))

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        f"Generated by KOGNOS · {datetime.utcnow().isoformat(timespec='seconds')}Z",
        ParagraphStyle("Footer", parent=styles["Body"],
                       textColor=colors.HexColor("#64748b"), fontSize=8),
    ))

    doc.build(story)
    return buf.getvalue()


def _stamp() -> str:
    return datetime.utcnow().strftime("%Y%m%d-%H%M%S")
