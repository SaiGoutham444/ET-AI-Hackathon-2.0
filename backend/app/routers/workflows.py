from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from ..database import get_db
from ..agents import orchestrator
from ..services.auth import get_current_user_optional, TenantContext
from ..services.tenant_query import tenant_ids

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


class IncidentReq(BaseModel):
    incident_id: str


class AssetReq(BaseModel):
    asset_tag: str


class ComplianceReq(BaseModel):
    body: str


@router.get("/catalog")
def catalog():
    return {
        "workflows": [
            {
                "id": "incident_investigation",
                "title": "Autonomous Incident Investigation",
                "description": (
                    "Chains 8 agents end-to-end starting from an incident — retrieves docs, builds graph subgraph, "
                    "runs RCA, snapshots maintenance health, checks compliance exposure, simulates failure cascade, "
                    "finds patterns, and synthesizes an executive briefing."
                ),
                "input": "incident_id",
                "steps": [
                    "Document Intelligence",
                    "Knowledge Graph",
                    "RCA Agent",
                    "Maintenance Intelligence",
                    "Compliance Intelligence",
                    "Failure-Impact Simulator",
                    "Lessons-Learned Engine",
                    "PlantGPT Synthesis",
                ],
            },
            {
                "id": "asset_deep_dive",
                "title": "Asset Deep-Dive",
                "description": (
                    "Builds a comprehensive picture of one asset across the corpus and graph — health, history, "
                    "risks, governing SOPs, regulatory exposure, downstream impact, and recommended next actions."
                ),
                "input": "asset_tag",
                "steps": [
                    "Document Intelligence",
                    "Knowledge Graph",
                    "Maintenance Intelligence",
                    "Lessons-Learned Engine",
                    "Compliance Intelligence",
                    "Failure-Impact Simulator",
                    "PlantGPT Synthesis",
                ],
            },
            {
                "id": "compliance_audit_package",
                "title": "Compliance Audit Package",
                "description": (
                    "Drafts an audit evidence package for one regulatory body — pulls relevant docs, scores against "
                    "requirements, surfaces related risk alerts, and synthesizes the package summary."
                ),
                "input": "body",
                "steps": [
                    "Document Intelligence",
                    "Compliance Intelligence",
                    "Lessons-Learned Engine",
                    "PlantGPT Synthesis",
                ],
            },
        ]
    }


@router.post("/incident-investigation")
def run_incident(
    req: IncidentReq,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    out = orchestrator.incident_investigation(req.incident_id, db, org_id=org_id, plant_id=plant_id)
    if "error" in out:
        raise HTTPException(404, out["error"])
    return out


@router.post("/asset-deep-dive")
def run_asset(
    req: AssetReq,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    out = orchestrator.asset_deep_dive(req.asset_tag, db, org_id=org_id, plant_id=plant_id)
    if "error" in out:
        raise HTTPException(404, out["error"])
    return out


@router.post("/compliance-audit-package")
def run_compliance(
    req: ComplianceReq,
    db: Session = Depends(get_db),
    tenant: TenantContext | None = Depends(get_current_user_optional),
):
    org_id, plant_id = tenant_ids(tenant)
    return orchestrator.compliance_audit_package(req.body, db, org_id=org_id, plant_id=plant_id)
