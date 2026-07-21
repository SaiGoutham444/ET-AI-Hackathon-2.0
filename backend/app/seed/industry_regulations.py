"""Seed industry-specific compliance regulations into a fresh tenant.

Pulls the regulations_seed array from industry_configs/{industry_id}/config.json
and inserts one Regulation row per item, scoped to (org_id, plant_id).

Idempotent — if the regulation code already exists for this tenant, skip."""
from __future__ import annotations
from sqlalchemy.orm import Session
from ..models import Regulation
from ..services import industry_config


def seed_industry_regulations(industry_id: str, org_id: int, plant_id: int, db: Session) -> int:
    """Return the number of new regulation rows inserted."""
    try:
        cfg = industry_config.get_config(industry_id)
    except Exception:
        return 0
    rows = cfg.get("regulations_seed", []) or []
    if not rows:
        return 0

    existing_codes = {
        r[0] for r in (
            db.query(Regulation.code)
              .filter(Regulation.org_id == org_id, Regulation.plant_id == plant_id)
              .all()
        )
    }
    inserted = 0
    for row in rows:
        code = row.get("code")
        if not code or code in existing_codes:
            continue
        db.add(Regulation(
            org_id=org_id,
            plant_id=plant_id,
            industry_id=industry_id,
            code=code,
            body=row.get("body", ""),
            title=row.get("title", ""),
            summary=row.get("summary", ""),
            compliance_score=float(row.get("compliance_score", 80.0)),
        ))
        inserted += 1
    if inserted:
        db.commit()
    return inserted
