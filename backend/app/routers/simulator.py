from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Asset
from ..schemas import SimulateRequest, SimulationResult
from ..agents import simulator
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope, tenant_ids

router = APIRouter(prefix="/api/simulator", tags=["simulator"])


@router.post("/run", response_model=SimulationResult)
def run(
    req: SimulateRequest,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    asset = scope(db.query(Asset), Asset, tenant).filter(Asset.tag == req.asset_tag).first()
    if not asset:
        raise HTTPException(404, "Asset not found")
    org_id, plant_id = tenant_ids(tenant)
    return simulator.simulate(req.asset_tag, db, org_id=org_id, plant_id=plant_id)
