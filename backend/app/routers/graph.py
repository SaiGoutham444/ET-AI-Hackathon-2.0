from fastapi import APIRouter, Depends
from ..services import graph_store
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_namespace import graph_ns

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.get("/all")
def all_graph(tenant: TenantContext | None = Depends(get_current_user_optional)):
    return graph_store.all_graph(namespace=graph_ns(tenant))


@router.get("/neighbors/{node_id}")
def neighbors(
    node_id: str,
    depth: int = 2,
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return graph_store.neighbors(node_id, depth=depth, namespace=graph_ns(tenant))


@router.get("/stats")
def stats(tenant: TenantContext | None = Depends(get_current_user_optional)):
    return graph_store.stats(namespace=graph_ns(tenant))


@router.get("/path")
def path(
    source: str,
    target: str,
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    return {"path": graph_store.find_path(source, target, namespace=graph_ns(tenant))}
