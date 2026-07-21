from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import SOP
from ..schemas import SOPOut
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope

router = APIRouter(prefix="/api/sops", tags=["sops"])


@router.get("", response_model=list[SOPOut])
def list_sops(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return scope(db.query(SOP), SOP, tenant).order_by(SOP.sop_id).all()


@router.get("/{sop_id}", response_model=SOPOut)
def get_sop(
    sop_id: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    s = scope(db.query(SOP), SOP, tenant).filter(SOP.sop_id == sop_id).first()
    if not s:
        raise HTTPException(404, "SOP not found")
    return s
