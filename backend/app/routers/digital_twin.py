from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Asset, Incident, WorkOrder, SOP, TimelineEvent
from ..services import graph_store
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope, tenant_ids
from ..services.tenant_namespace import graph_ns

router = APIRouter(prefix="/api/twin", tags=["twin"])


@router.get("/layout")
def layout(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    assets = scope(db.query(Asset), Asset, tenant).all()
    cols = {"Pump": 1, "Vessel": 2, "HeatExchanger": 3, "Compressor": 4, "Tank": 5, "Reactor": 6}
    placed = []
    type_counts = {}
    for a in assets:
        col = cols.get(a.asset_type, 7)
        row = type_counts.get(a.asset_type, 0)
        type_counts[a.asset_type] = row + 1
        placed.append({
            "tag": a.tag,
            "name": a.name,
            "type": a.asset_type,
            "x": 120 + col * 180,
            "y": 100 + row * 140,
            "health_score": a.health_score,
            "failure_risk": a.failure_risk,
            "status": a.status,
            "criticality": a.criticality,
        })
    return {"assets": placed}


@router.get("/asset/{tag}")
def asset_full(
    tag: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    a = scope(db.query(Asset), Asset, tenant).filter(Asset.tag == tag).first()
    if not a:
        raise HTTPException(404, "Asset not found")
    incidents = scope(db.query(Incident), Incident, tenant).filter(Incident.asset_tag == tag).order_by(Incident.occurred_at.desc()).all()
    wos = scope(db.query(WorkOrder), WorkOrder, tenant).filter(WorkOrder.asset_tag == tag).order_by(WorkOrder.scheduled_for.desc()).all()
    sops = scope(db.query(SOP), SOP, tenant).filter(SOP.asset_type == a.asset_type).all()
    events = scope(db.query(TimelineEvent), TimelineEvent, tenant).filter(TimelineEvent.asset_tag == tag).order_by(TimelineEvent.event_date.asc()).all()
    graph_sub = graph_store.neighbors(tag, depth=2, namespace=graph_ns(tenant))
    return {
        "asset": {
            "tag": a.tag,
            "name": a.name,
            "type": a.asset_type,
            "location": a.location,
            "criticality": a.criticality,
            "status": a.status,
            "install_date": a.install_date.isoformat(),
            "health_score": a.health_score,
            "failure_risk": a.failure_risk,
            "rul_days": a.rul_days,
            "meta": a.meta,
        },
        "incidents": [{"id": i.incident_id, "title": i.title, "severity": i.severity, "occurred_at": i.occurred_at.isoformat(), "description": i.description} for i in incidents],
        "work_orders": [{"id": w.wo_id, "description": w.description, "status": w.status, "priority": w.priority, "scheduled_for": w.scheduled_for.isoformat()} for w in wos],
        "sops": [{"id": s.sop_id, "title": s.title, "version": s.version} for s in sops],
        "timeline": [{"date": e.event_date.isoformat(), "type": e.event_type, "title": e.title, "details": e.details, "severity": e.severity} for e in events],
        "graph": graph_sub,
    }
