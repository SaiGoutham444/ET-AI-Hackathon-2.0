"""Organizations router — public registration + tenant-scoped reads."""
from __future__ import annotations
import re
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import (
    Organization, Plant, Department, Industry, IndustryConfiguration,
    User, AuditLog, Document
)
from ..schemas import OrgRegisterPayload, IndustryOut, TenantSelfOut, TokenPair
from ..services import auth, industry_config
from ..seed.industry_regulations import seed_industry_regulations
from ..seed.industry_starter_pack import seed_industry_starter_pack
from ..config import settings

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:80] or f"org-{uuid.uuid4().hex[:6]}"


@router.get("/industries", response_model=list[IndustryOut])
def list_industries(db: Session = Depends(get_db)):
    # File-system industries shown to the user (no DB required for browsing)
    return industry_config.available_industries()


@router.post("/register", response_model=TokenPair)
def register(body: OrgRegisterPayload, db: Session = Depends(get_db)):
    """Public endpoint — register org + plant + admin user atomically."""
    auth.validate_password_strength(body.admin_password)

    # 1. Verify industry exists (config file must be present)
    try:
        cfg = industry_config.get_config(body.industry_id)
    except ValueError:
        avail = [i["id"] for i in industry_config.available_industries()]
        raise HTTPException(400, f"Unknown industry '{body.industry_id}'. Available: {avail}")

    # 2. Email uniqueness
    email_norm = body.contact_email.lower().strip()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(409, "Email already registered")

    # 3. Ensure industry row exists in DB (for FK)
    ind = db.query(Industry).filter(Industry.id == body.industry_id).first()
    if not ind:
        ind = Industry(
            id=body.industry_id,
            name=cfg.get("industry_name", body.industry_id.title()),
            description=cfg.get("tagline", ""),
            icon=cfg.get("icon", "Factory"),
            color_primary=cfg.get("color_theme", {}).get("primary", "#0EA5E9"),
            color_accent=cfg.get("color_theme", {}).get("accent", "#38BDF8"),
            config_version=cfg.get("version", "1.0.0"),
        )
        db.add(ind)
        db.flush()

    # 4. Create organization
    slug = _slugify(body.org_name)
    if db.query(Organization).filter(Organization.slug == slug).first():
        slug = f"{slug}-{uuid.uuid4().hex[:4]}"
    org = Organization(
        uuid=str(uuid.uuid4()),
        name=body.org_name,
        slug=slug,
        industry_id=body.industry_id,
        contact_name=body.contact_name,
        contact_email=email_norm,
    )
    db.add(org)
    db.flush()

    # 5. Create plant
    plant = Plant(
        uuid=str(uuid.uuid4()),
        org_id=org.id,
        name=body.plant_name,
        slug=_slugify(body.plant_name),
        location_city=body.plant_location_city,
        location_state=body.plant_location_state,
        employee_count=body.employee_count,
    )
    db.add(plant)
    db.flush()

    # 6. Default departments
    for dept_name, dept_type in (
        ("Maintenance", "maintenance"),
        ("Safety & HSE", "safety"),
        ("Operations", "operations"),
        ("Quality", "quality"),
    ):
        db.add(Department(plant_id=plant.id, org_id=org.id, name=dept_name, dept_type=dept_type))

    # 7. Industry configuration record (overrides empty initially)
    db.add(IndustryConfiguration(
        org_id=org.id, plant_id=plant.id, industry_id=body.industry_id,
        config_version=cfg.get("version", "1.0.0"), overrides={},
    ))

    # 8. Admin user
    user = User(
        uuid=str(uuid.uuid4()),
        org_id=org.id, plant_id=plant.id,
        industry_id=body.industry_id,
        name=body.contact_name,
        email=email_norm,
        password_hash=auth.hash_password(body.admin_password),
        role="org_admin",
    )
    db.add(user)
    db.add(AuditLog(user_id=None, org_id=org.id, action="ORGANIZATION_REGISTERED",
                    resource_type="organization", resource_id=str(org.id),
                    meta={"industry": body.industry_id, "plant": plant.name}))
    db.commit()
    db.refresh(user)

    # Auto-seed industry compliance rules so the new tenant's dashboard isn't empty
    try:
        seeded = seed_industry_regulations(body.industry_id, org.id, plant.id, db)
        db.add(AuditLog(user_id=None, org_id=org.id, action="INDUSTRY_REGULATIONS_SEEDED",
                        resource_type="organization", resource_id=str(org.id),
                        meta={"industry": body.industry_id, "count": seeded}))
        db.commit()
    except Exception as e:
        db.add(AuditLog(user_id=None, org_id=org.id, action="INDUSTRY_REGULATIONS_SEED_FAILED",
                        success=False, meta={"error": str(e)[:200]}))
        db.commit()

    # Auto-seed industry starter pack (assets, incidents, SOPs, WOs, timeline, articles)
    try:
        pack_counts = seed_industry_starter_pack(body.industry_id, org.id, plant.id, db)
        db.add(AuditLog(user_id=None, org_id=org.id, action="INDUSTRY_STARTER_PACK_SEEDED",
                        resource_type="organization", resource_id=str(org.id),
                        meta={"industry": body.industry_id, "counts": pack_counts}))
        db.commit()
    except Exception as e:
        db.add(AuditLog(user_id=None, org_id=org.id, action="INDUSTRY_STARTER_PACK_SEED_FAILED",
                        success=False, meta={"error": str(e)[:200]}))
        db.commit()

    # 9. Build token pair (delegates to auth router helper logic inline)
    payload = {
        "sub": user.uuid, "user_id": user.id, "name": user.name, "email": user.email, "role": user.role,
        "org_id": org.id, "org_uuid": org.uuid, "org_name": org.name, "org_slug": org.slug,
        "plant_id": plant.id, "plant_uuid": plant.uuid, "plant_name": plant.name,
        "industry_id": body.industry_id, "dept_id": None,
    }
    access = auth.create_access_token(payload)
    refresh = auth.create_refresh_token(user.uuid)
    return TokenPair(
        access_token=access, refresh_token=refresh,
        user={"id": user.id, "uuid": user.uuid, "name": user.name, "email": user.email, "role": user.role},
        org={"id": org.id, "uuid": org.uuid, "name": org.name, "slug": org.slug, "industry_id": body.industry_id},
        plant={"id": plant.id, "uuid": plant.uuid, "name": plant.name,
               "location": f"{plant.location_city}, {plant.location_state}".strip(", ")},
    )


@router.get("/me", response_model=TenantSelfOut)
def org_self(
    user: auth.TenantContext = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == user.org_id).first()
    plant = db.query(Plant).filter(Plant.id == user.plant_id).first()
    ind_cfg = industry_config.get_config(user.industry_id)

    doc_count = db.query(Document).count()  # legacy global until full per-tenant migration
    user_count = db.query(User).filter(User.org_id == user.org_id).count()

    return TenantSelfOut(
        user={"id": user.user_id, "name": user.user_name, "email": user.user_email, "role": user.user_role},
        organization={
            "id": org.id, "uuid": org.uuid, "name": org.name, "slug": org.slug,
            "subscription_tier": org.subscription_tier, "industry_id": org.industry_id,
            "created_at": org.created_at.isoformat(),
        },
        plant={
            "id": plant.id, "uuid": plant.uuid, "name": plant.name,
            "location_city": plant.location_city, "location_state": plant.location_state,
            "employee_count": plant.employee_count,
        },
        industry={
            "id": user.industry_id,
            "name": ind_cfg.get("industry_name"),
            "icon": ind_cfg.get("icon"),
            "color_theme": ind_cfg.get("color_theme"),
            "tagline": ind_cfg.get("tagline"),
        },
        usage={
            "documents_ingested": doc_count,
            "users_count": user_count,
            "max_users": org.max_users,
            "max_documents": org.max_documents,
        },
    )


@router.get("/industry-config")
def org_industry_config(
    user: auth.TenantContext = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Full industry configuration package for the current tenant.
    Drives terminology, KPIs, navigation, dashboard layout on the frontend."""
    overrides_row = (
        db.query(IndustryConfiguration)
          .filter(IndustryConfiguration.org_id == user.org_id,
                  IndustryConfiguration.plant_id == user.plant_id)
          .first()
    )
    overrides = overrides_row.overrides if overrides_row else {}
    cfg = industry_config.get_config(user.industry_id, overrides=overrides)
    return cfg
