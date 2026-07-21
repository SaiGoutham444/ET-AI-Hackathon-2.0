from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AssetOut(BaseModel):
    id: int
    tag: str
    name: str
    asset_type: str
    location: str
    criticality: str
    health_score: float
    failure_risk: float
    rul_days: int
    status: str
    install_date: datetime
    meta: dict = {}

    class Config:
        from_attributes = True


class IncidentOut(BaseModel):
    id: int
    incident_id: str
    asset_tag: str
    title: str
    severity: str
    occurred_at: datetime
    description: str
    root_cause: str
    capa: str
    status: str

    class Config:
        from_attributes = True


class SOPOut(BaseModel):
    id: int
    sop_id: str
    title: str
    asset_type: str
    version: str
    content: str

    class Config:
        from_attributes = True


class RegulationOut(BaseModel):
    id: int
    code: str
    body: str
    title: str
    summary: str
    compliance_score: float

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: int
    filename: str
    doc_type: str
    uploaded_at: datetime
    page_count: int
    chunk_count: int
    entities: dict
    status: str

    class Config:
        from_attributes = True


class TimelineEventOut(BaseModel):
    id: int
    asset_tag: str
    event_type: str
    event_date: datetime
    title: str
    details: str
    severity: str

    class Config:
        from_attributes = True


class WorkOrderOut(BaseModel):
    id: int
    wo_id: str
    asset_tag: str
    description: str
    scheduled_for: datetime
    completed_at: datetime | None
    status: str
    priority: str

    class Config:
        from_attributes = True


class AskRequest(BaseModel):
    query: str
    top_k: int = 5


class GraphEvidence(BaseModel):
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []


class AskResponse(BaseModel):
    query: str
    answer: str
    confidence: float
    sources: list[dict[str, Any]] = []
    retrieved_chunks: list[dict[str, Any]] = []
    graph_evidence: GraphEvidence = GraphEvidence()
    related_assets: list[str] = []
    latency_ms: int = 0


class SimulateRequest(BaseModel):
    asset_tag: str


class SimulationResult(BaseModel):
    asset_tag: str
    affected_assets: list[dict[str, Any]]
    estimated_downtime_hours: float
    production_loss_usd: float
    risk_level: str
    recommended_actions: list[str]
    cascade_summary: str


class RCARequest(BaseModel):
    incident_id: str | None = None
    title: str | None = None
    description: str | None = None
    asset_tag: str | None = None


class RCAResult(BaseModel):
    title: str
    asset_tag: str
    timeline: list[dict[str, Any]]
    five_whys: list[str]
    fishbone: dict[str, list[str]]
    root_cause: str
    capa: list[str]
    recommendations: list[str]
    confidence: float


class DashboardKPIs(BaseModel):
    documents_processed: int
    compliance_score: float
    avg_asset_health: float
    high_risk_assets: int
    predicted_failures_30d: int
    knowledge_graph_nodes: int
    knowledge_graph_edges: int
    open_incidents: int
    maintenance_backlog: int
    incident_trend: list[dict[str, Any]]


class ComplianceReport(BaseModel):
    body: str
    overall_score: float
    items: list[dict[str, Any]]
    gaps: list[str]
    recommendations: list[str]


class CapturePayload(BaseModel):
    title: str
    author: str
    category: str
    content: str
    tags: list[str] = []


# ── ENTERPRISE: Auth + Org/Plant schemas ──────────────────────────────

class IndustryOut(BaseModel):
    id: str
    name: str
    tagline: str = ""
    icon: str = "Factory"
    color_theme: dict = {}
    version: str = "1.0.0"


class OrgRegisterPayload(BaseModel):
    org_name: str
    industry_id: str
    contact_name: str
    contact_email: str
    plant_name: str
    plant_location_city: str = ""
    plant_location_state: str = ""
    admin_password: str
    employee_count: int = 0


class LoginPayload(BaseModel):
    email: str
    password: str


class RefreshPayload(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 3600
    user: dict
    org: dict
    plant: dict


class TenantSelfOut(BaseModel):
    user: dict
    organization: dict
    plant: dict
    industry: dict
    usage: dict
