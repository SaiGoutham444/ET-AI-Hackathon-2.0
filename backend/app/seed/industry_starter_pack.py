"""Seed the industry-specific starter pack (assets, incidents, sops, work orders,
timeline events, knowledge articles) so a freshly registered tenant lands on
a fully populated dashboard on first login.

Reads industry_configs/{industry_id}/config.json → `starter_pack` object.
Idempotent — skips rows whose natural key already exists for this tenant."""
from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import Asset, Incident, SOP, WorkOrder, TimelineEvent, KnowledgeArticle
from ..services import industry_config, vector_store, graph_store


def _parse_date(v) -> datetime:
    if isinstance(v, datetime):
        return v
    if not v:
        return datetime.utcnow()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(v, fmt)
        except ValueError:
            continue
    return datetime.utcnow()


def seed_industry_starter_pack(industry_id: str, org_id: int, plant_id: int, db: Session) -> dict:
    """Return a per-table count of how many rows were inserted."""
    try:
        cfg = industry_config.get_config(industry_id)
    except Exception:
        return {}
    pack = cfg.get("starter_pack") or {}
    if not pack:
        return {}

    inserted: dict[str, int] = {}
    ns = f"tenant_{org_id}_{plant_id}"

    # ── Assets ────────────────────────────────────────────────
    existing_tags = {
        t[0] for t in db.query(Asset.tag)
                        .filter(Asset.org_id == org_id, Asset.plant_id == plant_id)
                        .all()
    }
    n = 0
    for row in pack.get("assets", []) or []:
        tag = row.get("tag")
        if not tag or tag in existing_tags:
            continue
        db.add(Asset(
            org_id=org_id, plant_id=plant_id,
            tag=tag,
            name=row.get("name", tag),
            asset_type=row.get("asset_type", "Equipment"),
            location=row.get("location", ""),
            install_date=_parse_date(row.get("install_date")),
            criticality=row.get("criticality", "Medium"),
            health_score=float(row.get("health_score", 85.0)),
            failure_risk=float(row.get("failure_risk", 0.15)),
            rul_days=int(row.get("rul_days", 365)),
            status=row.get("status", "Operational"),
            meta=row.get("meta") or {},
        ))
        # Graph node for the asset
        graph_store.add_node(
            tag, type="Asset", label=tag,
            name=row.get("name", tag),
            asset_type=row.get("asset_type", "Equipment"),
            criticality=row.get("criticality", "Medium"),
            namespace=ns,
        )
        n += 1
    inserted["assets"] = n

    # ── Incidents ─────────────────────────────────────────────
    existing_inc = {
        t[0] for t in db.query(Incident.incident_id)
                        .filter(Incident.org_id == org_id, Incident.plant_id == plant_id)
                        .all()
    }
    n = 0
    for row in pack.get("incidents", []) or []:
        iid = row.get("incident_id")
        if not iid or iid in existing_inc:
            continue
        db.add(Incident(
            org_id=org_id, plant_id=plant_id,
            incident_id=iid,
            asset_tag=row.get("asset_tag", ""),
            title=row.get("title", ""),
            severity=row.get("severity", "Medium"),
            occurred_at=_parse_date(row.get("occurred_at")),
            description=row.get("description", ""),
            root_cause=row.get("root_cause", ""),
            capa=row.get("capa", ""),
            status=row.get("status", "Closed"),
        ))
        graph_store.add_node(iid, type="Incident", label=iid, severity=row.get("severity", "Medium"), title=row.get("title", ""), namespace=ns)
        if row.get("asset_tag"):
            graph_store.add_edge(iid, row["asset_tag"], "FAILED_IN", namespace=ns)
        n += 1
    inserted["incidents"] = n

    # ── SOPs ─────────────────────────────────────────────────
    existing_sop = {
        t[0] for t in db.query(SOP.sop_id)
                        .filter(SOP.org_id == org_id, SOP.plant_id == plant_id)
                        .all()
    }
    n = 0
    for row in pack.get("sops", []) or []:
        sid = row.get("sop_id")
        if not sid or sid in existing_sop:
            continue
        db.add(SOP(
            org_id=org_id, plant_id=plant_id,
            sop_id=sid,
            title=row.get("title", sid),
            asset_type=row.get("asset_type", "General"),
            content=row.get("content", ""),
            version=row.get("version", "1.0"),
        ))
        graph_store.add_node(sid, type="SOP", label=sid, title=row.get("title", sid), namespace=ns)
        n += 1
    inserted["sops"] = n

    # ── Work Orders ───────────────────────────────────────────
    existing_wo = {
        t[0] for t in db.query(WorkOrder.wo_id)
                        .filter(WorkOrder.org_id == org_id, WorkOrder.plant_id == plant_id)
                        .all()
    }
    n = 0
    for row in pack.get("work_orders", []) or []:
        wo = row.get("wo_id")
        if not wo or wo in existing_wo:
            continue
        db.add(WorkOrder(
            org_id=org_id, plant_id=plant_id,
            wo_id=wo,
            asset_tag=row.get("asset_tag", ""),
            description=row.get("description", ""),
            scheduled_for=_parse_date(row.get("scheduled_for")),
            status=row.get("status", "Open"),
            priority=row.get("priority", "Medium"),
        ))
        n += 1
    inserted["work_orders"] = n

    # ── Timeline events ───────────────────────────────────────
    # No natural unique key — dedupe by (asset_tag, event_date, title)
    existing_tl = {
        (t[0], t[1].isoformat(), t[2])
        for t in db.query(TimelineEvent.asset_tag, TimelineEvent.event_date, TimelineEvent.title)
                   .filter(TimelineEvent.org_id == org_id, TimelineEvent.plant_id == plant_id)
                   .all()
    }
    n = 0
    for row in pack.get("timeline_events", []) or []:
        d = _parse_date(row.get("event_date"))
        key = (row.get("asset_tag", ""), d.isoformat(), row.get("title", ""))
        if key in existing_tl:
            continue
        db.add(TimelineEvent(
            org_id=org_id, plant_id=plant_id,
            asset_tag=row.get("asset_tag", ""),
            event_type=row.get("event_type", "Info"),
            event_date=d,
            title=row.get("title", ""),
            details=row.get("details", ""),
            severity=row.get("severity", "Info"),
        ))
        n += 1
    inserted["timeline_events"] = n

    # ── Knowledge articles ────────────────────────────────────
    existing_art = {
        t[0] for t in db.query(KnowledgeArticle.title)
                        .filter(KnowledgeArticle.org_id == org_id, KnowledgeArticle.plant_id == plant_id)
                        .all()
    }
    n = 0
    for row in pack.get("knowledge_articles", []) or []:
        title = row.get("title")
        if not title or title in existing_art:
            continue
        db.add(KnowledgeArticle(
            org_id=org_id, plant_id=plant_id,
            title=title,
            author=row.get("author", ""),
            category=row.get("category", "General"),
            content=row.get("content", ""),
            tags=row.get("tags") or [],
        ))
        n += 1
    inserted["knowledge_articles"] = n

    db.commit()
    return inserted
