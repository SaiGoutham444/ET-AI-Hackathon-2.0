from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import TimelineEvent
from ..schemas import TimelineEventOut
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope

router = APIRouter(prefix="/api/timeline", tags=["timeline"])


@router.get("/{tag}", response_model=list[TimelineEventOut])
def by_asset(
    tag: str,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    q = scope(db.query(TimelineEvent), TimelineEvent, tenant).filter(TimelineEvent.asset_tag == tag)
    return q.order_by(TimelineEvent.event_date.asc()).all()


@router.get("", response_model=list[TimelineEventOut])
def all_events(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return scope(db.query(TimelineEvent), TimelineEvent, tenant).order_by(TimelineEvent.event_date.asc()).all()
