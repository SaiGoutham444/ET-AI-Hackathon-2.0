from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..agents import compliance, compliance_car
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import tenant_ids
from ..services.industry_ctx import build_ctx as build_industry_ctx

router = APIRouter(prefix="/api/compliance", tags=["compliance"])


@router.get("/all")
def all_bodies(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return compliance.all_bodies(db, org_id=org_id, plant_id=plant_id)


@router.get("/{body}")
def by_body(
    body: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return compliance.report(body, db, org_id=org_id, plant_id=plant_id)


@router.post("/car/{regulation_code}")
def generate_car(
    regulation_code: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    """Generate a structured Corrective Action Record for a regulation gap."""
    org_id, plant_id = tenant_ids(tenant)
    car = compliance_car.generate_car(
        regulation_code, db, org_id=org_id, plant_id=plant_id,
        industry_ctx=build_industry_ctx(tenant),
    )
    if "error" in car:
        raise HTTPException(404, car["error"])
    return car
