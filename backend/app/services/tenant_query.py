"""Tenant scoping helper. One place to enforce the WHERE clause so we can't
forget it in any given router."""
from __future__ import annotations
from typing import Optional, Type
from sqlalchemy.orm import Query
from .auth import TenantContext

DEFAULT_ORG_ID = 1   # OMEGA REFINERY
DEFAULT_PLANT_ID = 1


def tenant_ids(tenant: Optional[TenantContext]) -> tuple[int, int]:
    """Resolve (org_id, plant_id) for an authenticated or anonymous caller."""
    if tenant is None:
        return DEFAULT_ORG_ID, DEFAULT_PLANT_ID
    return tenant.org_id, tenant.plant_id


def scope(q: Query, model: Type, tenant: Optional[TenantContext]) -> Query:
    """Apply WHERE org_id=X AND plant_id=Y to a query."""
    org_id, plant_id = tenant_ids(tenant)
    return q.filter(model.org_id == org_id, model.plant_id == plant_id)
