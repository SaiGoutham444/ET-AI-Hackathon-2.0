from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    tag: Mapped[str] = mapped_column(String(32), index=True)  # uniqueness now per-tenant, enforced in code
    name: Mapped[str] = mapped_column(String(128))
    asset_type: Mapped[str] = mapped_column(String(64))  # Pump, Vessel, HeatExchanger
    location: Mapped[str] = mapped_column(String(128))
    install_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    criticality: Mapped[str] = mapped_column(String(16), default="Medium")  # High, Medium, Low
    health_score: Mapped[float] = mapped_column(Float, default=85.0)
    failure_risk: Mapped[float] = mapped_column(Float, default=0.15)
    rul_days: Mapped[int] = mapped_column(Integer, default=365)
    status: Mapped[str] = mapped_column(String(32), default="Operational")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    incident_id: Mapped[str] = mapped_column(String(32), index=True)
    asset_tag: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(256))
    severity: Mapped[str] = mapped_column(String(16))  # Critical, High, Medium, Low
    occurred_at: Mapped[datetime] = mapped_column(DateTime)
    description: Mapped[str] = mapped_column(Text)
    root_cause: Mapped[str] = mapped_column(Text, default="")
    capa: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="Closed")


class SOP(Base):
    __tablename__ = "sops"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    sop_id: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(256))
    asset_type: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(String(16), default="1.0")


class Regulation(Base):
    __tablename__ = "regulations"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    industry_id: Mapped[str | None] = mapped_column(String(50), nullable=True, default="refinery")
    code: Mapped[str] = mapped_column(String(32), index=True)
    body: Mapped[str] = mapped_column(String(32))  # OISD, FactoryAct, PESO, etc.
    title: Mapped[str] = mapped_column(String(256))
    summary: Mapped[str] = mapped_column(Text)
    compliance_score: Mapped[float] = mapped_column(Float, default=80.0)


class WorkOrder(Base):
    __tablename__ = "work_orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    wo_id: Mapped[str] = mapped_column(String(32), index=True)
    asset_tag: Mapped[str] = mapped_column(String(32), index=True)
    description: Mapped[str] = mapped_column(Text)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Open")
    priority: Mapped[str] = mapped_column(String(16), default="Medium")


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    filename: Mapped[str] = mapped_column(String(256))
    doc_type: Mapped[str] = mapped_column(String(64))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    entities: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="Processed")


class TimelineEvent(Base):
    __tablename__ = "timeline_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    asset_tag: Mapped[str] = mapped_column(String(32), index=True)
    event_type: Mapped[str] = mapped_column(String(32))
    event_date: Mapped[datetime] = mapped_column(DateTime)
    title: Mapped[str] = mapped_column(String(256))
    details: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(16), default="Info")


class KnowledgeArticle(Base):
    __tablename__ = "knowledge_articles"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    plant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, default=1)
    title: Mapped[str] = mapped_column(String(256))
    author: Mapped[str] = mapped_column(String(128))
    category: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(Text)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ── ENTERPRISE MULTI-TENANT TABLES ─────────────────────────────────────
# Additive — existing single-tenant code keeps working; new endpoints
# operate against these.

class Industry(Base):
    __tablename__ = "industries"
    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # 'refinery', 'steel', 'oil_gas', 'pharma'
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(100), default="Factory")
    color_primary: Mapped[str] = mapped_column(String(7), default="#0EA5E9")
    color_accent: Mapped[str] = mapped_column(String(7), default="#38BDF8")
    is_active: Mapped[bool] = mapped_column(default=True)
    config_version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(300))
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    org_type: Mapped[str] = mapped_column(String(50), default="company")
    industry_id: Mapped[str] = mapped_column(String(50), ForeignKey("industries.id"))
    country: Mapped[str] = mapped_column(String(100), default="India")
    timezone: Mapped[str] = mapped_column(String(100), default="Asia/Kolkata")
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    contact_name: Mapped[str] = mapped_column(String(200), default="")
    contact_email: Mapped[str] = mapped_column(String(255), default="")
    contact_phone: Mapped[str] = mapped_column(String(50), default="")
    subscription_tier: Mapped[str] = mapped_column(String(50), default="free")
    max_plants: Mapped[int] = mapped_column(Integer, default=1)
    max_users: Mapped[int] = mapped_column(Integer, default=5)
    max_documents: Mapped[int] = mapped_column(Integer, default=100)
    is_active: Mapped[bool] = mapped_column(default=True)
    onboarding_complete: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Plant(Base):
    __tablename__ = "plants"
    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    name: Mapped[str] = mapped_column(String(300))
    slug: Mapped[str] = mapped_column(String(100))
    location_city: Mapped[str] = mapped_column(String(200), default="")
    location_state: Mapped[str] = mapped_column(String(200), default="")
    location_country: Mapped[str] = mapped_column(String(100), default="India")
    production_capacity: Mapped[str] = mapped_column(String(200), default="")
    employee_count: Mapped[int] = mapped_column(Integer, default=0)
    year_established: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id"))
    org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    name: Mapped[str] = mapped_column(String(200))
    dept_type: Mapped[str] = mapped_column(String(100), default="general")
    is_active: Mapped[bool] = mapped_column(default=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    plant_id: Mapped[int | None] = mapped_column(ForeignKey("plants.id"), nullable=True)
    dept_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    industry_id: Mapped[str | None] = mapped_column(String(50), ForeignKey("industries.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), default="engineer")  # platform_admin|org_admin|engineer|supervisor|field_tech
    is_active: Mapped[bool] = mapped_column(default=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class IndustryConfiguration(Base):
    __tablename__ = "industry_configurations"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id"))
    industry_id: Mapped[str] = mapped_column(String(50), ForeignKey("industries.id"))
    config_version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    # Most config served from JSON files; this row stores per-tenant overrides
    overrides: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(200))
    resource_type: Mapped[str] = mapped_column(String(100), default="")
    resource_id: Mapped[str] = mapped_column(String(255), default="")
    success: Mapped[bool] = mapped_column(default=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
