"""Resolve which vector-store / graph namespace a request should target.

Rule of thumb:
- Authenticated request → tenant.chroma_collection / tenant.graph_namespace
- Anonymous request    → the DEFAULT TENANT namespace (Org #1 / Plant #1)

The "default tenant" is the OMEGA REFINERY org bootstrapped at startup. The
existing unauthenticated demo therefore continues to work — it just talks to
the same physical namespace as the authenticated demo admin would.
"""
from __future__ import annotations
from typing import Optional
from .auth import TenantContext

DEFAULT_TENANT_NS = "tenant_1_1"   # OMEGA REFINERY org=1 plant=1


def vector_ns(tenant: Optional[TenantContext]) -> str:
    """Chroma collection / in-memory store key for this tenant."""
    return tenant.chroma_collection if tenant else DEFAULT_TENANT_NS


def graph_ns(tenant: Optional[TenantContext]) -> str:
    """Knowledge-graph namespace for this tenant. Aliases vector_ns so a single
    string identifies the tenant across both storage layers."""
    return tenant.chroma_collection if tenant else DEFAULT_TENANT_NS
