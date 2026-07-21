"""Bootstrap the default tenant (Org #1 = OMEGA REFINERY) so the existing
single-tenant demo data is owned by a real org+plant+admin user.

Idempotent — safe to call on every startup."""
from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from ..database import SessionLocal
from ..models import (
    Industry, Organization, Plant, Department, IndustryConfiguration, User, AuditLog,
    Regulation, Asset,
)
from ..services import auth, industry_config
from .industry_regulations import seed_industry_regulations
from .industry_starter_pack import seed_industry_starter_pack


def ensure_default_tenant() -> dict:
    db: Session = SessionLocal()
    try:
        # 1. Ensure all known industries exist as rows (for FKs)
        for ind in industry_config.available_industries():
            row = db.query(Industry).filter(Industry.id == ind["id"]).first()
            if not row:
                db.add(Industry(
                    id=ind["id"], name=ind["name"], description=ind.get("tagline", ""),
                    icon=ind.get("icon", "Factory"),
                    color_primary=ind.get("color_theme", {}).get("primary", "#0EA5E9"),
                    color_accent=ind.get("color_theme", {}).get("accent", "#38BDF8"),
                    config_version=ind.get("version", "1.0.0"),
                ))
        db.commit()

        # 2. Ensure default Org #1 + Plant #1
        org = db.query(Organization).filter(Organization.slug == "omega-refinery").first()
        if not org:
            org = Organization(
                uuid=str(uuid.uuid4()),
                name="OMEGA REFINERY",
                slug="omega-refinery",
                industry_id="refinery",
                contact_name="Demo Admin",
                contact_email="admin@omega.demo",
                subscription_tier="enterprise",
                max_plants=10, max_users=50, max_documents=10000,
                onboarding_complete=True,
            )
            db.add(org)
            db.flush()

        plant = db.query(Plant).filter(Plant.org_id == org.id).first()
        if not plant:
            plant = Plant(
                uuid=str(uuid.uuid4()),
                org_id=org.id,
                name="OMEGA Refinery — Main Plant",
                slug="omega-main",
                location_city="Visakhapatnam", location_state="Andhra Pradesh",
                employee_count=1200,
            )
            db.add(plant)
            db.flush()

        # 3. Departments
        if not db.query(Department).filter(Department.plant_id == plant.id).first():
            for dn, dt in (("Maintenance", "maintenance"), ("Safety & HSE", "safety"),
                            ("Operations", "operations"), ("Quality", "quality")):
                db.add(Department(plant_id=plant.id, org_id=org.id, name=dn, dept_type=dt))

        # 4. Industry configuration row
        if not db.query(IndustryConfiguration).filter(
            IndustryConfiguration.org_id == org.id, IndustryConfiguration.plant_id == plant.id
        ).first():
            db.add(IndustryConfiguration(
                org_id=org.id, plant_id=plant.id, industry_id="refinery",
                config_version="1.0.0", overrides={},
            ))

        # 5. Default admin user (demo creds)
        admin = db.query(User).filter(User.email == "admin@omega.demo").first()
        if not admin:
            admin = User(
                uuid=str(uuid.uuid4()),
                org_id=org.id, plant_id=plant.id, industry_id="refinery",
                name="Demo Admin", email="admin@omega.demo",
                password_hash=auth.hash_password("Admin@1234"),
                role="org_admin",
            )
            db.add(admin)
            db.add(AuditLog(org_id=org.id, action="DEFAULT_TENANT_BOOTSTRAP",
                            resource_type="organization", resource_id=str(org.id)))

        # 6. Engineer demo user
        eng = db.query(User).filter(User.email == "engineer@omega.demo").first()
        if not eng:
            eng = User(
                uuid=str(uuid.uuid4()),
                org_id=org.id, plant_id=plant.id, industry_id="refinery",
                name="Eng. Priya Nair", email="engineer@omega.demo",
                password_hash=auth.hash_password("Engineer@1234"),
                role="engineer",
            )
            db.add(eng)

        db.commit()

        # 7. Backfill industry regulations for any tenant (incl. the default
        # OMEGA REFINERY tenant and any tenants registered before the
        # regulations_seed feature was added). Idempotent.
        regs_backfilled: dict[str, int] = {}
        pack_backfilled: dict[str, dict] = {}
        for o in db.query(Organization).all():
            plants_for_org = db.query(Plant).filter(Plant.org_id == o.id).all()
            for p in plants_for_org:
                # Regulations backfill — skip only if this tenant already has regs
                if db.query(Regulation).filter(
                    Regulation.org_id == o.id, Regulation.plant_id == p.id
                ).count() == 0:
                    n = seed_industry_regulations(o.industry_id, o.id, p.id, db)
                    if n:
                        regs_backfilled[f"{o.slug}:{p.slug}"] = n
                # Starter pack backfill — skip only if this tenant already has assets
                if db.query(Asset).filter(
                    Asset.org_id == o.id, Asset.plant_id == p.id
                ).count() == 0:
                    counts = seed_industry_starter_pack(o.industry_id, o.id, p.id, db)
                    if counts and any(counts.values()):
                        pack_backfilled[f"{o.slug}:{p.slug}"] = counts

        return {
            "org_id": org.id, "plant_id": plant.id,
            "admin_email": "admin@omega.demo", "admin_password": "Admin@1234",
            "engineer_email": "engineer@omega.demo", "engineer_password": "Engineer@1234",
            "regulations_backfilled": regs_backfilled,
            "starter_packs_backfilled": pack_backfilled,
        }
    finally:
        db.close()
