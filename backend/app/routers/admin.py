"""Admin endpoints for org-admins — invite team, add plants, change roles.

Every action is gated on the caller being `org_admin` OR `platform_admin` of
the SAME organization as the target. Cross-tenant admin actions are 403 even
for platform_admin outside the target org (deliberate — this is a per-org
admin surface, not a system-console)."""
from __future__ import annotations
import re
import secrets
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog, Organization, Plant, User
from ..services import auth
from ..services import notifications
from ..seed.industry_starter_pack import seed_industry_starter_pack
from ..seed.industry_regulations import seed_industry_regulations

router = APIRouter(prefix="/api/organizations/admin", tags=["admin"])

ALLOWED_ROLES = {"org_admin", "engineer", "supervisor", "field_tech"}


# ── auth gates ───────────────────────────────────────────────────────

def require_org_admin(
    tenant: auth.TenantContext = Depends(auth.get_current_user),
) -> auth.TenantContext:
    if tenant.user_role not in ("org_admin", "platform_admin"):
        raise HTTPException(403, "org_admin role required")
    return tenant


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:80] or f"item-{uuid.uuid4().hex[:6]}"


# ── payloads ────────────────────────────────────────────────────────

class InviteUserPayload(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    role: str = Field(default="engineer")
    plant_id: Optional[int] = None
    temporary_password: Optional[str] = Field(default=None, min_length=8, max_length=200)


class AddPlantPayload(BaseModel):
    name: str = Field(min_length=2, max_length=300)
    location_city: str = ""
    location_state: str = ""
    location_country: str = "India"
    employee_count: int = 0


class ChangeRolePayload(BaseModel):
    role: str


# ── endpoints ───────────────────────────────────────────────────────

@router.get("/users")
def list_users(
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    """List all users in the caller's organization."""
    rows = db.query(User).filter(User.org_id == tenant.org_id).order_by(User.id).all()
    return [{
        "id": u.id, "uuid": u.uuid, "name": u.name, "email": u.email,
        "role": u.role, "is_active": u.is_active,
        "plant_id": u.plant_id,
        "last_login": u.last_login.isoformat() if u.last_login else None,
        "created_at": u.created_at.isoformat(),
    } for u in rows]


@router.post("/users/invite")
def invite_user(
    body: InviteUserPayload,
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    """Create a new user in the caller's org. Returns a temporary password
    (the admin shares it with the invitee out-of-band). No email is sent —
    we don't have SMTP wired in. The invitee changes it on first login later."""
    if body.role not in ALLOWED_ROLES:
        raise HTTPException(400, f"Invalid role. Allowed: {sorted(ALLOWED_ROLES)}")

    email_norm = body.email.lower().strip()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(409, "Email already registered")

    org = db.query(Organization).filter(Organization.id == tenant.org_id).first()
    user_count = db.query(User).filter(User.org_id == tenant.org_id).count()
    if user_count >= org.max_users:
        raise HTTPException(
            402,
            f"Org has reached user limit ({org.max_users}). Upgrade subscription to add more.",
        )

    # Default plant: caller's plant (safe multi-plant default)
    plant_id = body.plant_id or tenant.plant_id
    plant = db.query(Plant).filter(
        Plant.id == plant_id, Plant.org_id == tenant.org_id,
    ).first()
    if not plant:
        raise HTTPException(400, "plant_id not found in this organization")

    temp_password = body.temporary_password or _generate_temp_password()
    auth.validate_password_strength(temp_password)

    user = User(
        uuid=str(uuid.uuid4()),
        org_id=tenant.org_id,
        plant_id=plant.id,
        industry_id=tenant.industry_id,
        name=body.name.strip(),
        email=email_norm,
        password_hash=auth.hash_password(temp_password),
        role=body.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(AuditLog(
        user_id=tenant.user_id, org_id=tenant.org_id,
        action="USER_INVITED", resource_type="user", resource_id=str(user.id),
        meta={"email": user.email, "role": user.role, "invited_by": tenant.user_email},
    ))
    db.commit()

    notifications.publish(tenant.org_id, "user.invited", {
        "email": user.email, "role": user.role,
        "invited_by": tenant.user_email,
    })

    return {
        "user": {
            "id": user.id, "uuid": user.uuid, "name": user.name, "email": user.email,
            "role": user.role, "plant_id": user.plant_id,
        },
        "temporary_password": temp_password,
        "note": "Share this password out-of-band. The invitee should change it on first login.",
    }


@router.post("/users/{user_id}/role")
def change_user_role(
    user_id: int,
    body: ChangeRolePayload,
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    """Change a user's role. Cannot demote yourself. Cannot escalate to
    platform_admin (only that role can create another)."""
    if body.role not in ALLOWED_ROLES:
        raise HTTPException(400, f"Invalid role. Allowed: {sorted(ALLOWED_ROLES)}")
    if user_id == tenant.user_id:
        raise HTTPException(400, "You cannot change your own role")

    user = db.query(User).filter(
        User.id == user_id, User.org_id == tenant.org_id,
    ).first()
    if not user:
        raise HTTPException(404, "User not found in this organization")

    old_role = user.role
    if old_role == body.role:
        return {"user_id": user.id, "role": user.role, "changed": False}

    user.role = body.role
    db.add(AuditLog(
        user_id=tenant.user_id, org_id=tenant.org_id,
        action="USER_ROLE_CHANGED", resource_type="user", resource_id=str(user.id),
        meta={"old_role": old_role, "new_role": body.role, "target_email": user.email},
    ))
    db.commit()
    notifications.publish(tenant.org_id, "user.role_changed", {
        "email": user.email, "old_role": old_role, "new_role": body.role,
        "by": tenant.user_email,
    })
    return {"user_id": user.id, "email": user.email, "role": user.role, "changed": True}


@router.post("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: int,
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    if user_id == tenant.user_id:
        raise HTTPException(400, "You cannot deactivate yourself")
    user = db.query(User).filter(
        User.id == user_id, User.org_id == tenant.org_id,
    ).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = False
    db.add(AuditLog(
        user_id=tenant.user_id, org_id=tenant.org_id,
        action="USER_DEACTIVATED", resource_type="user", resource_id=str(user.id),
        meta={"email": user.email},
    ))
    db.commit()
    return {"user_id": user.id, "is_active": False}


@router.get("/plants")
def list_plants(
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(Plant).filter(Plant.org_id == tenant.org_id).order_by(Plant.id).all()
    return [{
        "id": p.id, "uuid": p.uuid, "name": p.name,
        "location_city": p.location_city, "location_state": p.location_state,
        "employee_count": p.employee_count, "is_active": p.is_active,
    } for p in rows]


@router.post("/plants")
def add_plant(
    body: AddPlantPayload,
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
    seed_starter_pack: bool = False,
):
    """Add a new plant under the caller's org. Optionally seeds the tenant's
    industry starter pack + regulations into the new plant so it comes online
    with the same content as the first plant did on registration."""
    org = db.query(Organization).filter(Organization.id == tenant.org_id).first()
    plant_count = db.query(Plant).filter(Plant.org_id == tenant.org_id).count()
    if plant_count >= org.max_plants:
        raise HTTPException(
            402,
            f"Org has reached plant limit ({org.max_plants}). Upgrade subscription to add more.",
        )

    plant = Plant(
        uuid=str(uuid.uuid4()),
        org_id=tenant.org_id,
        name=body.name.strip(),
        slug=_slugify(body.name),
        location_city=body.location_city.strip(),
        location_state=body.location_state.strip(),
        location_country=body.location_country.strip() or "India",
        employee_count=max(0, int(body.employee_count)),
        is_active=True,
    )
    db.add(plant)
    db.flush()

    db.add(AuditLog(
        user_id=tenant.user_id, org_id=tenant.org_id,
        action="PLANT_CREATED", resource_type="plant", resource_id=str(plant.id),
        meta={"name": plant.name, "created_by": tenant.user_email},
    ))
    db.commit()

    seeded_counts = None
    if seed_starter_pack:
        try:
            seed_industry_regulations(tenant.industry_id, tenant.org_id, plant.id, db)
            seeded_counts = seed_industry_starter_pack(
                tenant.industry_id, tenant.org_id, plant.id, db,
            )
            db.add(AuditLog(
                user_id=tenant.user_id, org_id=tenant.org_id,
                action="PLANT_STARTER_PACK_SEEDED",
                resource_type="plant", resource_id=str(plant.id),
                meta={"industry": tenant.industry_id, "counts": seeded_counts},
            ))
            db.commit()
        except Exception as e:
            db.add(AuditLog(
                user_id=tenant.user_id, org_id=tenant.org_id,
                action="PLANT_STARTER_PACK_SEED_FAILED",
                resource_type="plant", resource_id=str(plant.id),
                success=False, meta={"error": str(e)[:200]},
            ))
            db.commit()

    notifications.publish(tenant.org_id, "plant.created", {
        "name": plant.name,
        "location": f"{plant.location_city}, {plant.location_state}".strip(", "),
        "by": tenant.user_email,
    })

    return {
        "plant": {
            "id": plant.id, "uuid": plant.uuid, "name": plant.name,
            "location_city": plant.location_city, "location_state": plant.location_state,
            "employee_count": plant.employee_count,
        },
        "seed_counts": seeded_counts,
    }


@router.get("/audit-log")
def audit_log(
    limit: int = 50,
    tenant: auth.TenantContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    """Recent admin actions in this org. Read-only observability for the
    org_admin — useful for compliance evidence trails."""
    limit = max(1, min(500, int(limit)))
    rows = (
        db.query(AuditLog)
          .filter(AuditLog.org_id == tenant.org_id)
          .order_by(AuditLog.id.desc())
          .limit(limit)
          .all()
    )
    return [{
        "id": r.id, "user_id": r.user_id, "action": r.action,
        "resource_type": r.resource_type, "resource_id": r.resource_id,
        "success": r.success, "meta": r.meta,
        "at": r.created_at.isoformat() if r.created_at else None,
    } for r in rows]


def _generate_temp_password() -> str:
    """Generate an 12-char password satisfying validate_password_strength."""
    # 1 upper + 1 digit + 1 special + 9 mixed = 12 chars
    specials = "!@#$%&*"
    body = secrets.token_urlsafe(9).replace("-", "A").replace("_", "1")[:9]
    return f"K{body}{secrets.randbelow(10)}{secrets.choice(specials)}"
