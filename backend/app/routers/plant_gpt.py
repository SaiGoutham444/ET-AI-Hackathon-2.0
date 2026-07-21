from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import AskRequest, AskResponse
from ..agents import plant_gpt
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_namespace import vector_ns
from ..services import industry_config
from ..services.industry_ctx import build_ctx as build_industry_ctx

router = APIRouter(prefix="/api/plantgpt", tags=["plantgpt"])


@router.post("/ask", response_model=AskResponse)
def ask(
    req: AskRequest,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return plant_gpt.ask(
        req.query, req.top_k, db,
        namespace=vector_ns(tenant), industry_ctx=build_industry_ctx(tenant),
    )


@router.get("/suggestions")
def suggestions(tenant: TenantContext | None = Depends(get_current_user_optional)):
    if tenant:
        try:
            cfg = industry_config.get_config(tenant.industry_id)
            queries = cfg.get("demo_queries", [])
            if queries:
                return {"items": queries}
        except Exception:
            pass
    return {
        "items": [
            "Why did Pump P101 fail?",
            "Show all incidents related to P101.",
            "Generate a maintenance plan for the pump fleet.",
            "Which SOP governs the shutdown of P101?",
            "What are our open OISD compliance gaps?",
            "What happens if Heat Exchanger HX101 fails tomorrow?",
            "Summarize lessons learned from the 2024 seal failure.",
        ]
    }
