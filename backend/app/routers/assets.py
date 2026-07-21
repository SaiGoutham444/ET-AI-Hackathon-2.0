from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Asset
from ..schemas import AssetOut
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.get("", response_model=list[AssetOut])
def list_assets(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return scope(db.query(Asset), Asset, tenant).order_by(Asset.tag.asc()).all()


@router.get("/{tag}", response_model=AssetOut)
def get_asset(
    tag: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    a = scope(db.query(Asset), Asset, tenant).filter(Asset.tag == tag).first()
    if not a:
        raise HTTPException(404, "Asset not found")
    return a
