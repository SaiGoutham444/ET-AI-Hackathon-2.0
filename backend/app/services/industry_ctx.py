"""Build the compact `industry_ctx` dict that agents feed to the LLM system
prompt (see services.llm._industry_system).

Kept as a tiny separate module so every LLM-facing router can `from
..services.industry_ctx import build_ctx` without pulling a router into
another router's import graph."""
from __future__ import annotations
from .auth import TenantContext
from . import industry_config


def build_ctx(tenant: TenantContext | None) -> dict | None:
    if not tenant:
        return None
    try:
        cfg = industry_config.get_config(tenant.industry_id)
    except Exception:
        return None
    compliance = cfg.get("compliance_framework") or {}
    vocab = cfg.get("vocabulary") or {}
    return {
        "org_name": tenant.org_name,
        "industry_name": cfg.get("industry_name"),
        "primary_regulator": compliance.get("primary_regulator"),
        "regulations": compliance.get("regulations", []),
        "acronyms": vocab.get("acronyms", {}),
        "terminology_overrides": cfg.get("terminology_overrides", {}),
        "prohibited_cross_terms": vocab.get("prohibited_cross_terms", []),
    }
