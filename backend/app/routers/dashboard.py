from datetime import datetime, timedelta
from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Document, Asset, Incident, WorkOrder, Regulation
from ..schemas import DashboardKPIs
from ..services import graph_store
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope
from ..services.tenant_namespace import graph_ns

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/kpis", response_model=DashboardKPIs)
def kpis(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    docs = scope(db.query(Document), Document, tenant).count()
    assets = scope(db.query(Asset), Asset, tenant).all()
    regs = scope(db.query(Regulation), Regulation, tenant).all()
    incidents = scope(db.query(Incident), Incident, tenant).all()
    wos = scope(db.query(WorkOrder), WorkOrder, tenant).all()
    graph_stats = graph_store.stats(namespace=graph_ns(tenant))

    avg_health = sum(a.health_score for a in assets) / len(assets) if assets else 0
    avg_comp = sum(r.compliance_score for r in regs) / len(regs) if regs else 0
    high_risk = sum(1 for a in assets if a.failure_risk >= 0.35)
    predicted = sum(1 for a in assets if a.rul_days <= 30)
    open_inc = sum(1 for i in incidents if i.status != "Closed")
    backlog = sum(1 for w in wos if w.status == "Open")

    # 12-month incident trend
    now = datetime.utcnow()
    months = [(now - timedelta(days=30 * (11 - i))).strftime("%b %y") for i in range(12)]
    counts = Counter()
    for i in incidents:
        key = i.occurred_at.strftime("%b %y")
        counts[key] += 1
    trend = [{"month": m, "incidents": counts.get(m, 0)} for m in months]

    return DashboardKPIs(
        documents_processed=docs,
        compliance_score=round(avg_comp, 1),
        avg_asset_health=round(avg_health, 1),
        high_risk_assets=high_risk,
        predicted_failures_30d=predicted,
        knowledge_graph_nodes=graph_stats["nodes"],
        knowledge_graph_edges=graph_stats["edges"],
        open_incidents=open_inc,
        maintenance_backlog=backlog,
        incident_trend=trend,
    )
