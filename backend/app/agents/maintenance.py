from __future__ import annotations
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..models import Asset, Incident, WorkOrder


def asset_health_report(tag: str, db: Session, org_id: int = 1, plant_id: int = 1) -> dict:
    asset = (
        db.query(Asset)
          .filter(Asset.org_id == org_id, Asset.plant_id == plant_id, Asset.tag == tag)
          .first()
    )
    if not asset:
        return {"error": f"Asset {tag} not found"}
    incidents = (
        db.query(Incident)
          .filter(Incident.org_id == org_id, Incident.plant_id == plant_id, Incident.asset_tag == tag)
          .order_by(Incident.occurred_at.desc())
          .all()
    )
    wos = (
        db.query(WorkOrder)
          .filter(WorkOrder.org_id == org_id, WorkOrder.plant_id == plant_id, WorkOrder.asset_tag == tag)
          .order_by(WorkOrder.scheduled_for.desc())
          .all()
    )

    risk_level = "Low"
    if asset.failure_risk >= 0.6 or asset.health_score < 50:
        risk_level = "Critical"
    elif asset.failure_risk >= 0.35 or asset.health_score < 70:
        risk_level = "High"
    elif asset.failure_risk >= 0.2 or asset.health_score < 85:
        risk_level = "Medium"

    recs: list[str] = []
    if asset.health_score < 70:
        recs.append(f"Schedule immediate inspection of {tag} (health score {asset.health_score:.0f}/100)")
    if asset.failure_risk >= 0.4:
        recs.append("Initiate condition-based monitoring; reduce service load by 20%")
    if any(i.severity in ("Critical", "High") for i in incidents):
        recs.append("Review last RCA and verify CAPA closure")
    if asset.rul_days < 90:
        recs.append(f"Plan overhaul within {asset.rul_days} days (RUL trigger)")
    if not recs:
        recs.append("Maintain current PM cycle; trend vibration and lube health weekly")

    trend = []
    base = asset.health_score
    for d in range(12):
        delta = (-1.2 * d) if asset.failure_risk > 0.35 else (-0.3 * d)
        trend.append({"month": (datetime.utcnow() - timedelta(days=(11 - d) * 30)).strftime("%b %y"), "health": max(0, min(100, base + delta))})

    return {
        "asset": {
            "tag": asset.tag,
            "name": asset.name,
            "type": asset.asset_type,
            "location": asset.location,
            "criticality": asset.criticality,
            "status": asset.status,
        },
        "health_score": asset.health_score,
        "failure_risk": asset.failure_risk,
        "risk_level": risk_level,
        "rul_days": asset.rul_days,
        "recent_incidents": [
            {"id": i.incident_id, "title": i.title, "severity": i.severity, "occurred_at": i.occurred_at.isoformat()}
            for i in incidents[:5]
        ],
        "open_work_orders": [
            {"id": w.wo_id, "description": w.description, "priority": w.priority, "scheduled_for": w.scheduled_for.isoformat()}
            for w in wos if w.status == "Open"
        ],
        "recommendations": recs,
        "health_trend": trend,
    }


def fleet_ranking(db: Session, org_id: int = 1, plant_id: int = 1) -> list[dict]:
    assets = db.query(Asset).filter(Asset.org_id == org_id, Asset.plant_id == plant_id).all()
    out = []
    for a in assets:
        risk_level = "Low"
        if a.failure_risk >= 0.6 or a.health_score < 50:
            risk_level = "Critical"
        elif a.failure_risk >= 0.35 or a.health_score < 70:
            risk_level = "High"
        elif a.failure_risk >= 0.2 or a.health_score < 85:
            risk_level = "Medium"
        out.append({
            "tag": a.tag,
            "name": a.name,
            "type": a.asset_type,
            "health_score": a.health_score,
            "failure_risk": a.failure_risk,
            "rul_days": a.rul_days,
            "risk_level": risk_level,
            "criticality": a.criticality,
            "status": a.status,
        })
    out.sort(key=lambda x: (-x["failure_risk"], x["health_score"]))
    return out
