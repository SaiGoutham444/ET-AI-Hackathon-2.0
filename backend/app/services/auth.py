"""JWT auth + bcrypt password hashing per blueprint Section 10 / 16."""
from __future__ import annotations
import os
import jwt
import bcrypt
import re
from datetime import datetime, timedelta
from dataclasses import dataclass
from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from typing import Optional

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "kognos-dev-secret-change-in-prod-eeb1a3f0c4b7")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_DAYS = 7

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def validate_password_strength(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    if not re.search(r"[A-Z]", password):
        raise HTTPException(400, "Password must contain an uppercase letter")
    if not re.search(r"[0-9]", password):
        raise HTTPException(400, "Password must contain a digit")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(400, "Password must contain a special character")


def create_access_token(payload: dict) -> str:
    data = payload.copy()
    data.update({
        "type": "access",
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    })
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_uuid: str) -> str:
    data = {
        "sub": user_uuid,
        "type": "refresh",
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    }
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token has expired", headers={"WWW-Authenticate": "Bearer"})
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token", headers={"WWW-Authenticate": "Bearer"})
    if payload.get("type") != expected_type:
        raise HTTPException(401, f"Expected {expected_type} token")
    return payload


@dataclass
class TenantContext:
    """Carried through every authenticated request — drives ChromaDB collection
    name, graph namespace, and industry configuration selection."""
    user_id: int
    user_uuid: str
    user_name: str
    user_email: str
    user_role: str
    org_id: int
    org_uuid: str
    org_name: str
    org_slug: str
    plant_id: int
    plant_uuid: str
    plant_name: str
    industry_id: str
    dept_id: Optional[int] = None

    @property
    def chroma_collection(self) -> str:
        # Per-tenant collection name — server-derived, never user-supplied
        return f"tenant_{self.org_id}_{self.plant_id}"

    @property
    def graph_namespace(self) -> str:
        return f"graph_{self.org_id}_{self.plant_id}"


def context_from_payload(payload: dict) -> TenantContext:
    return TenantContext(
        user_id=payload["user_id"],
        user_uuid=payload["sub"],
        user_name=payload["name"],
        user_email=payload["email"],
        user_role=payload["role"],
        org_id=payload["org_id"],
        org_uuid=payload["org_uuid"],
        org_name=payload["org_name"],
        org_slug=payload["org_slug"],
        plant_id=payload["plant_id"],
        plant_uuid=payload["plant_uuid"],
        plant_name=payload["plant_name"],
        industry_id=payload["industry_id"],
        dept_id=payload.get("dept_id"),
    )


# FastAPI dependencies
async def get_current_user_optional(token: str | None = Depends(oauth2_scheme)) -> TenantContext | None:
    if not token:
        return None
    try:
        payload = decode_token(token, expected_type="access")
        return context_from_payload(payload)
    except HTTPException:
        return None


async def get_current_user(token: str | None = Depends(oauth2_scheme)) -> TenantContext:
    if not token:
        raise HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    payload = decode_token(token, expected_type="access")
    return context_from_payload(payload)


def require_roles(*allowed: str):
    """FastAPI dependency factory that enforces role membership."""
    async def dependency(user: TenantContext = Depends(get_current_user)) -> TenantContext:
        if user.user_role not in allowed:
            raise HTTPException(
                403,
                f"Access denied. Required roles: {', '.join(allowed)}. Your role: {user.user_role}",
            )
        return user
    return dependency
