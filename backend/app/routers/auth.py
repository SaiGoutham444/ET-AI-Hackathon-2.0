"""Auth router — login, register-user (within an existing org), refresh, /me."""
from __future__ import annotations
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Organization, Plant, Industry, AuditLog
from ..schemas import LoginPayload, RefreshPayload, TokenPair
from ..services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _build_token_pair(user: User, db: Session) -> TokenPair:
    org = db.query(Organization).filter(Organization.id == user.org_id).first()
    plant = db.query(Plant).filter(Plant.id == user.plant_id).first()
    if not (org and plant):
        raise HTTPException(500, "User missing tenant binding")
    payload = {
        "sub": user.uuid,
        "user_id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "org_id": org.id,
        "org_uuid": org.uuid,
        "org_name": org.name,
        "org_slug": org.slug,
        "plant_id": plant.id,
        "plant_uuid": plant.uuid,
        "plant_name": plant.name,
        "industry_id": user.industry_id or org.industry_id,
        "dept_id": user.dept_id,
    }
    access = auth.create_access_token(payload)
    refresh = auth.create_refresh_token(user.uuid)
    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        user={"id": user.id, "uuid": user.uuid, "name": user.name, "email": user.email, "role": user.role},
        org={"id": org.id, "uuid": org.uuid, "name": org.name, "slug": org.slug, "industry_id": org.industry_id},
        plant={"id": plant.id, "uuid": plant.uuid, "name": plant.name, "location": f"{plant.location_city}, {plant.location_state}".strip(", ")},
    )


@router.post("/login", response_model=TokenPair)
def login(body: LoginPayload, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if not user or not auth.verify_password(body.password, user.password_hash):
        db.add(AuditLog(user_id=user.id if user else None, action="LOGIN_FAILED", success=False, meta={"email": body.email}))
        db.commit()
        raise HTTPException(401, "Invalid credentials")
    if not user.is_active:
        raise HTTPException(403, "Account deactivated")
    user.last_login = datetime.utcnow()
    db.add(AuditLog(user_id=user.id, org_id=user.org_id, action="LOGIN", success=True))
    db.commit()
    return _build_token_pair(user, db)


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshPayload, db: Session = Depends(get_db)):
    payload = auth.decode_token(body.refresh_token, expected_type="refresh")
    user = db.query(User).filter(User.uuid == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(401, "User no longer active")
    return _build_token_pair(user, db)


@router.get("/me")
def me(user: auth.TenantContext = Depends(auth.get_current_user)):
    return {
        "user_id": user.user_id, "uuid": user.user_uuid,
        "name": user.user_name, "email": user.user_email, "role": user.user_role,
        "org": {"id": user.org_id, "uuid": user.org_uuid, "name": user.org_name, "slug": user.org_slug},
        "plant": {"id": user.plant_id, "uuid": user.plant_uuid, "name": user.plant_name},
        "industry_id": user.industry_id,
        "chroma_collection": user.chroma_collection,
        "graph_namespace": user.graph_namespace,
    }
