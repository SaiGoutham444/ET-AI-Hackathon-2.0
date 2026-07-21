from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import KnowledgeArticle
from ..schemas import CapturePayload
from ..agents import lessons as lessons_agent
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import scope, tenant_ids

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


@router.get("/patterns")
def patterns(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return lessons_agent.patterns(db, org_id=org_id, plant_id=plant_id)


@router.get("/articles")
def articles(
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    rows = scope(db.query(KnowledgeArticle), KnowledgeArticle, tenant).order_by(KnowledgeArticle.created_at.desc()).all()
    return [{"id": r.id, "title": r.title, "author": r.author, "category": r.category, "content": r.content, "tags": r.tags, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/capture")
def capture(
    payload: CapturePayload,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    art = KnowledgeArticle(
        org_id=org_id,
        plant_id=plant_id,
        title=payload.title,
        author=payload.author,
        category=payload.category,
        content=payload.content,
        tags=payload.tags,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    return {"id": art.id, "title": art.title, "created_at": art.created_at.isoformat()}
