from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..agents import maintenance
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import tenant_ids

router = APIRouter(prefix="/api/maintenance", tags=["maintenance"])


@router.get("/fleet")
def fleet(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return maintenance.fleet_ranking(db, org_id=org_id, plant_id=plant_id)


@router.get("/asset/{tag}")
def asset_report(
    tag: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    out = maintenance.asset_health_report(tag, db, org_id=org_id, plant_id=plant_id)
    if "error" in out:
        raise HTTPException(404, out["error"])
    return out
