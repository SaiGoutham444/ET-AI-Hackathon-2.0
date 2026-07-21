from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Incident
from ..schemas import IncidentOut, RCARequest, RCAResult
from ..agents import rca
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope, tenant_ids
from ..services.industry_ctx import build_ctx as build_industry_ctx

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return scope(db.query(Incident), Incident, tenant).order_by(Incident.occurred_at.desc()).all()


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    inc = scope(db.query(Incident), Incident, tenant).filter(Incident.incident_id == incident_id).first()
    if not inc:
        raise HTTPException(404, "Incident not found")
    return inc


@router.post("/rca", response_model=RCAResult)
def run_rca(
    req: RCARequest,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return rca.run_rca(
        req.incident_id, req.title, req.description, req.asset_tag,
        db, org_id=org_id, plant_id=plant_id,
        industry_ctx=build_industry_ctx(tenant),
    )
