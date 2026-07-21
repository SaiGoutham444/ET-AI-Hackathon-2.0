"""Omega Refinery demo seed — the P101 failure chain story.

Run via: python -m app.seed.omega_refinery
Or auto-runs on first server start if DB is empty.
"""
from __future__ import annotations
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from ..database import Base, engine, SessionLocal
from ..models import Asset, Incident, SOP, Regulation, WorkOrder, Document, TimelineEvent, KnowledgeArticle
from ..services import vector_store, graph_store, chunking


# ------------ Domain data ------------

ASSETS = [
    {"tag": "P101", "name": "Crude Feed Pump P101", "asset_type": "Pump", "location": "Unit-100 / CDU Bay-A",
     "criticality": "High", "health_score": 58.0, "failure_risk": 0.62, "rul_days": 45, "status": "Degraded",
     "meta": {"flow_rate_m3h": 320, "head_m": 95, "driver": "3300V Motor", "manufacturer": "Sulzer"}},
    {"tag": "P102", "name": "Crude Feed Pump P102 (Standby)", "asset_type": "Pump", "location": "Unit-100 / CDU Bay-A",
     "criticality": "High", "health_score": 82.0, "failure_risk": 0.22, "rul_days": 280, "status": "Operational",
     "meta": {"flow_rate_m3h": 320, "head_m": 95, "driver": "3300V Motor"}},
    {"tag": "M201", "name": "CDU Charge Motor M201", "asset_type": "Pump", "location": "Unit-200 / Reformer",
     "criticality": "Medium", "health_score": 78.0, "failure_risk": 0.18, "rul_days": 220, "status": "Operational",
     "meta": {"power_kw": 1200}},
    {"tag": "C301", "name": "Recycle Gas Compressor C301", "asset_type": "Compressor", "location": "Unit-300 / Hydrocracker",
     "criticality": "High", "health_score": 71.0, "failure_risk": 0.34, "rul_days": 150, "status": "Operational",
     "meta": {"type": "Centrifugal", "stages": 3}},
    {"tag": "V401", "name": "Crude Settling Vessel V401", "asset_type": "Vessel", "location": "Unit-400 / Tank Farm",
     "criticality": "Medium", "health_score": 88.0, "failure_risk": 0.11, "rul_days": 480, "status": "Operational",
     "meta": {"capacity_m3": 1500}},
    {"tag": "HX101", "name": "Crude Preheat Exchanger HX101", "asset_type": "HeatExchanger", "location": "Unit-100 / CDU",
     "criticality": "High", "health_score": 65.0, "failure_risk": 0.41, "rul_days": 110, "status": "Degraded",
     "meta": {"duty_mw": 28, "shells": 2}},
    {"tag": "T501", "name": "Naphtha Storage Tank T501", "asset_type": "Tank", "location": "Tank Farm North",
     "criticality": "Medium", "health_score": 90.0, "failure_risk": 0.09, "rul_days": 700, "status": "Operational",
     "meta": {"capacity_m3": 8000}},
    {"tag": "R601", "name": "Hydrocracker Reactor R601", "asset_type": "Reactor", "location": "Unit-600",
     "criticality": "High", "health_score": 79.0, "failure_risk": 0.21, "rul_days": 380, "status": "Operational",
     "meta": {"pressure_bar": 180, "catalyst": "Pt/Al2O3"}},
]

# Graph relationships between assets (used by Failure Impact Simulator)
CONNECTIONS = [
    ("P101", "HX101", "FEEDS"),
    ("P102", "HX101", "FEEDS"),
    ("HX101", "R601", "FEEDS"),
    ("V401", "P101", "FEEDS"),
    ("V401", "P102", "FEEDS"),
    ("C301", "R601", "SUPPLIES"),
    ("R601", "T501", "PRODUCES"),
    ("M201", "C301", "DRIVES"),
]


INCIDENTS = [
    {"incident_id": "INC-2024-018", "asset_tag": "P101",
     "title": "P101 mechanical seal failure & hydrocarbon leak",
     "severity": "Critical",
     "occurred_at": datetime(2024, 8, 15, 3, 42),
     "description": (
         "Mechanical seal failed on Crude Feed Pump P101 at 03:42 hrs causing a hydrocarbon leak in CDU Bay-A. "
         "Emergency shutdown executed per SOP-PUMP-001. No injuries. Root cause traced to bearing overheating "
         "following deferred preventive maintenance. Vibration alert from April 2023 had not been escalated to a work order. "
         "Regulatory report filed under OISD-178 reporting window. Investigation completed 2024-09-01."),
     "root_cause": "Deferred PM after unescalated 2023 vibration alert → bearing overheating → mechanical seal failure.",
     "capa": "Mandatory work-order creation on Level-2 vibration alerts. Quarterly seal inspection. CBM rollout for P-class pumps.",
     "status": "Closed"},
    {"incident_id": "INC-2024-005", "asset_tag": "HX101",
     "title": "HX101 tube bundle fouling detected during turnaround",
     "severity": "Medium",
     "occurred_at": datetime(2024, 3, 20, 10, 15),
     "description": (
         "Heat exchanger HX101 showed 18% duty reduction during turnaround. Tube bundle fouling identified. "
         "Cleaning performed; recommended online fouling monitor installation. Linked to P101 outlet temperature drift. "
         "SOP-HEX-002 referenced."),
     "root_cause": "Fouling from upstream crude variability; no online cleanliness monitoring.",
     "capa": "Install fouling factor monitor. Update HX101 PM frequency.",
     "status": "Closed"},
    {"incident_id": "INC-2023-042", "asset_tag": "P101",
     "title": "P101 vibration alert (Level-2) — not escalated",
     "severity": "Medium",
     "occurred_at": datetime(2023, 4, 12, 14, 22),
     "description": (
         "Level-2 vibration alert raised on Pump P101 on 2023-04-12. Trend showed gradual rise over 8 weeks. "
         "No work order created; alert logged as 'watch'. This event is the leading indicator for INC-2024-018."),
     "root_cause": "Escalation procedure gap. Alert was logged as 'watch' instead of triggering a work order.",
     "capa": "Update escalation matrix. Any Level-2 vibration alert must auto-create a WO.",
     "status": "Closed"},
    {"incident_id": "INC-2024-022", "asset_tag": "C301",
     "title": "C301 surge event during throughput change",
     "severity": "High",
     "occurred_at": datetime(2024, 9, 5, 8, 30),
     "description": "Recycle gas compressor C301 experienced surge during planned throughput change. Anti-surge controller intervened.",
     "root_cause": "Anti-surge controller margin set too tight after recent recalibration.",
     "capa": "Re-tune anti-surge controller; add automated margin self-test.",
     "status": "Closed"},
    {"incident_id": "INC-2024-031", "asset_tag": "V401",
     "title": "V401 level transmitter drift",
     "severity": "Low",
     "occurred_at": datetime(2024, 11, 18, 6, 0),
     "description": "Crude settling vessel V401 level transmitter showed 4% drift over 60 days.",
     "root_cause": "Sensor calibration drift; impulse line partial blockage suspected.",
     "capa": "Re-calibrate sensor; flush impulse line; add 90-day calibration cycle.",
     "status": "Closed"},
]


SOPS = [
    {"sop_id": "SOP-PUMP-001", "title": "Safe Startup, Shutdown and Emergency Isolation of Pumps", "asset_type": "Pump", "version": "3.2",
     "content": (
         "SOP-PUMP-001: This procedure governs the safe startup, normal shutdown, and emergency isolation of all P-class pumps "
         "including P101 and P102. Pre-start checks: confirm suction valve fully open, discharge valve cracked, lube oil level "
         "above sight glass mid-line, mechanical seal flush pressure within 0.2-0.5 barg of stuffing box. Vibration baseline must "
         "be captured within first 5 minutes of operation; any deviation > Level-1 (Alarm) or Level-2 (Trip) requires immediate "
         "work-order generation and engineering review. References OISD-150 and OISD-178. Last reviewed 2024-10.")},
    {"sop_id": "SOP-HEX-002", "title": "Heat Exchanger Online Cleanliness Monitoring", "asset_type": "HeatExchanger", "version": "1.4",
     "content": (
         "SOP-HEX-002: Heat exchangers including HX101 must have fouling factor monitored at minimum weekly. "
         "Trigger thresholds: 10% duty reduction → schedule cleaning, 20% → mandatory cleaning at next opportunity. "
         "Online cleanliness monitors are required for High-criticality services. References OISD-150.")},
    {"sop_id": "SOP-COMP-003", "title": "Centrifugal Compressor Anti-Surge Operation", "asset_type": "Compressor", "version": "2.1",
     "content": "SOP-COMP-003: Anti-surge controller tuning, surge margin verification, and recovery actions for centrifugal compressors including C301."},
    {"sop_id": "SOP-VESSEL-004", "title": "Vessel Integrity & Level Transmitter Calibration", "asset_type": "Vessel", "version": "1.0",
     "content": "SOP-VESSEL-004: Quarterly calibration of vessel level transmitters; impulse line flush procedure; references Factory Act §41."},
    {"sop_id": "SOP-EMERG-005", "title": "Plant-wide Emergency Shutdown (ESD) Procedure", "asset_type": "Plant", "version": "5.0",
     "content": "SOP-EMERG-005: ESD level definitions, manual & automatic activation, post-ESD verification. References PESO-9 storage rules and OISD-116."},
]


REGULATIONS = [
    {"code": "OISD-178", "body": "OISD", "title": "Plant Maintenance & Inspection",
     "summary": "Mandates PM cycles, vibration trending, and escalation for rotating equipment. Reporting window 30 days for Critical incidents.",
     "compliance_score": 72.0},
    {"code": "OISD-150", "body": "OISD", "title": "Equipment Maintenance & Reliability",
     "summary": "Maintenance KPIs, RCM application, condition-based maintenance triggers for High-criticality equipment.",
     "compliance_score": 84.0},
    {"code": "OISD-116", "body": "OISD", "title": "Fire Protection in Petroleum Refineries",
     "summary": "Fire water network design, deluge systems, ESD interlocks for hydrocarbon-bearing equipment.",
     "compliance_score": 91.0},
    {"code": "FACTORYACT-41", "body": "FACTORYACT", "title": "Factory Act §41 — Safety of Pressure Equipment",
     "summary": "Inspection cadence and competent-person certification for vessels and pressure equipment.",
     "compliance_score": 88.0},
    {"code": "FACTORYACT-7A", "body": "FACTORYACT", "title": "Factory Act §7A — General Safety Duties",
     "summary": "Safety committee composition, hazard register maintenance, employee training records.",
     "compliance_score": 80.0},
    {"code": "PESO-9", "body": "PESO", "title": "PESO Rule 9 — Storage of Petroleum Class A/B/C",
     "summary": "Storage tank licensing, capacity validation, grounding, dyke integrity, breathing valve inspection.",
     "compliance_score": 68.0},
    {"code": "PESO-32", "body": "PESO", "title": "PESO Rule 32 — Pipeline Safety",
     "summary": "Cross-country and in-plant petroleum pipeline integrity and right-of-way rules.",
     "compliance_score": 78.0},
]


WORK_ORDERS = [
    {"wo_id": "WO-90021", "asset_tag": "P101", "description": "Replace mechanical seal kit; full bearing inspection.",
     "scheduled_for": datetime(2024, 9, 2), "completed_at": datetime(2024, 9, 4), "status": "Closed", "priority": "Critical"},
    {"wo_id": "WO-90048", "asset_tag": "P101", "description": "Install online vibration trend monitor.",
     "scheduled_for": datetime(2024, 9, 15), "completed_at": None, "status": "Open", "priority": "High"},
    {"wo_id": "WO-90052", "asset_tag": "HX101", "description": "Tube bundle hydroblast cleaning.",
     "scheduled_for": datetime(2024, 12, 20), "completed_at": None, "status": "Open", "priority": "High"},
    {"wo_id": "WO-90060", "asset_tag": "C301", "description": "Re-tune anti-surge controller; margin self-test.",
     "scheduled_for": datetime(2024, 10, 12), "completed_at": datetime(2024, 10, 14), "status": "Closed", "priority": "High"},
    {"wo_id": "WO-90071", "asset_tag": "V401", "description": "Re-calibrate level transmitter; impulse line flush.",
     "scheduled_for": datetime(2024, 12, 1), "completed_at": None, "status": "Open", "priority": "Medium"},
    {"wo_id": "WO-90080", "asset_tag": "P102", "description": "Annual mechanical seal inspection (preventive).",
     "scheduled_for": datetime(2025, 2, 15), "completed_at": None, "status": "Open", "priority": "Medium"},
]


TIMELINE_EVENTS = [
    # P101 — full story
    {"asset_tag": "P101", "event_type": "Install", "event_date": datetime(2017, 6, 1),
     "title": "P101 commissioned", "details": "Sulzer ZE 300 commissioned at Unit-100 CDU Bay-A.", "severity": "Info"},
    {"asset_tag": "P101", "event_type": "Maintenance", "event_date": datetime(2020, 11, 10),
     "title": "Major overhaul — bearings, seal, coupling", "details": "Scheduled overhaul. All within spec post-run.", "severity": "Info"},
    {"asset_tag": "P101", "event_type": "Inspection", "event_date": datetime(2023, 4, 12),
     "title": "Level-2 vibration alert (NOT ESCALATED)", "details": "8-week rising trend. Logged as 'watch' — no work order created. Root-cause leading indicator.", "severity": "Medium"},
    {"asset_tag": "P101", "event_type": "Maintenance", "event_date": datetime(2024, 2, 8),
     "title": "Bearing overheating reported", "details": "Operator log shows elevated bearing temperature. PM cycle deferred to optimize unit throughput.", "severity": "High"},
    {"asset_tag": "P101", "event_type": "Incident", "event_date": datetime(2024, 8, 15),
     "title": "Mechanical seal failure — hydrocarbon leak", "details": "Emergency shutdown. INC-2024-018 raised. Minor fire averted by ESD.", "severity": "Critical"},
    {"asset_tag": "P101", "event_type": "Maintenance", "event_date": datetime(2024, 9, 4),
     "title": "Seal kit replacement + bearing inspection", "details": "WO-90021 closed. Returned to service after performance test.", "severity": "Info"},
    {"asset_tag": "P101", "event_type": "Audit", "event_date": datetime(2024, 9, 3),
     "title": "OISD-178 audit finding logged", "details": "External auditor flagged PM escalation gap. CAPA assigned.", "severity": "High"},
    # HX101
    {"asset_tag": "HX101", "event_type": "Install", "event_date": datetime(2014, 4, 1), "title": "HX101 commissioned", "details": "2-shell exchanger, 28 MW duty.", "severity": "Info"},
    {"asset_tag": "HX101", "event_type": "Incident", "event_date": datetime(2024, 3, 20), "title": "Fouling-driven duty reduction", "details": "INC-2024-005. 18% duty drop.", "severity": "Medium"},
    {"asset_tag": "HX101", "event_type": "Maintenance", "event_date": datetime(2024, 4, 1), "title": "Tube bundle cleaning", "details": "Manual hydroblast.", "severity": "Info"},
    # C301
    {"asset_tag": "C301", "event_type": "Incident", "event_date": datetime(2024, 9, 5), "title": "Surge event during throughput change", "details": "INC-2024-022. Anti-surge controller intervened.", "severity": "High"},
    # V401
    {"asset_tag": "V401", "event_type": "Incident", "event_date": datetime(2024, 11, 18), "title": "Level transmitter drift", "details": "INC-2024-031.", "severity": "Low"},
]


KNOWLEDGE_ARTICLES = [
    {"title": "P101 incident: full narrative for new engineers", "author": "Eng. Ramesh Kumar", "category": "Lessons Learned",
     "content": ("New engineers should read INC-2024-018 alongside INC-2023-042. The April 2023 Level-2 vibration alert "
                 "is the single biggest leading indicator we have for late-stage seal failures. When you see a Level-2 "
                 "alert on any P-class pump, do not log it as 'watch'. Create a work order. Period."),
     "tags": ["P101", "vibration", "seal", "escalation"]},
    {"title": "How we use OISD-178 reports as a forcing function", "author": "Eng. Priya Nair", "category": "Compliance Practice",
     "content": ("OISD-178 audit findings are not paperwork — every finding becomes a graph node in the Industrial Brain. "
                 "If you can't trace a finding to a specific asset, document, and CAPA in the graph, your closure is fake."),
     "tags": ["OISD", "audit", "graph"]},
    {"title": "Tribal knowledge: HX101 fouling signature", "author": "Eng. David Mathew", "category": "Field Knowledge",
     "content": ("HX101 has a fouling signature peculiar to monsoon crude variability. Watch outlet temperature drift "
                 "and inter-stage delta-P. The drift starts 3-4 weeks before duty drops show up."),
     "tags": ["HX101", "fouling", "monsoon"]},
]


# Long-form synthetic 'documents' that get chunked and embedded
DEMO_DOCUMENTS = [
    {
        "filename": "OmegaRefinery_Maintenance_Log_2023-2024.txt",
        "doc_type": "Maintenance Log",
        "text": (
            "Maintenance Log — Pump P101 (Crude Feed Pump, Unit-100 CDU Bay-A).\n"
            "2023-04-12: Level-2 vibration alert raised by online monitor on P101. Trend rising over preceding 8 weeks. "
            "Operations logged the event as 'watch'. No work order was created. Engineer on shift: Eng. Suresh Patel. "
            "Reviewer: Eng. Ramesh Kumar.\n"
            "2024-02-08: Bearing temperature reading on P101 elevated by 14°C above baseline. Lubrication top-up performed. "
            "Preventive maintenance work order WO-89001 deferred due to unit throughput targets.\n"
            "2024-05-21: Vibration trend on P101 crossed Level-2 threshold a second time. Logged but again not escalated "
            "to a work order. Cross-reference SOP-PUMP-001 section 4.3 (escalation matrix).\n"
            "2024-08-15: Catastrophic mechanical seal failure on P101 at 03:42 hrs. Hydrocarbon leak in CDU Bay-A. "
            "Emergency shutdown executed per SOP-PUMP-001. INC-2024-018 raised. WO-90021 created.\n"
            "2024-09-04: WO-90021 closed — mechanical seal kit replaced, bearings inspected and within new tolerance. "
            "P101 returned to service after vibration baseline and performance test.\n"
            "2024-09-03: Auditor logged OISD-178 finding — PM escalation gap. CAPA assigned to Eng. Priya Nair.\n"
        ),
    },
    {
        "filename": "OmegaRefinery_Incident_Report_INC-2024-018.txt",
        "doc_type": "Incident Report",
        "text": (
            "Incident Report INC-2024-018.\n"
            "Asset: Pump P101 (Crude Feed Pump). Date of Event: 2024-08-15 03:42 hrs.\n"
            "Severity: Critical. Reporting authority: OISD-178 reporting window.\n"
            "Sequence of events: Bearing temperature on P101 exceeded trip threshold causing mechanical seal "
            "degradation and a hydrocarbon leak. Emergency shutdown was executed per SOP-PUMP-001. No injuries. "
            "Minor fire averted by ESD interlock. Containment achieved within 12 minutes.\n"
            "Root cause analysis: A Level-2 vibration alert raised on 2023-04-12 (INC-2023-042) was logged as a watch "
            "item and never escalated to a work order. Subsequent bearing wear and lube oil contamination went "
            "undetected for 16 months. Seal faces failed under combined thermal and mechanical loading.\n"
            "Contributing factors: Deferred PM in Feb-2024; absence of online lube-quality sensors on P101; "
            "escalation matrix in SOP-PUMP-001 was not enforced; HX101 outlet temperature drift in Mar-2024 was a "
            "co-symptom that should have triggered a deeper investigation.\n"
            "CAPA actions: Mandatory work-order creation on any Level-2 vibration alert. Quarterly seal-face inspections "
            "added to PM checklist. Condition-based monitoring rolled out across P-class pumps. SOP-PUMP-001 v3.2 "
            "issued with updated escalation matrix. Compliance owner Eng. Priya Nair; target closure 2024-12-31.\n"
            "Linked SOPs: SOP-PUMP-001, SOP-HEX-002. Linked regulations: OISD-178, OISD-150, Factory Act §41.\n"
        ),
    },
    {
        "filename": "OmegaRefinery_SOP_PUMP_001.txt",
        "doc_type": "SOP",
        "text": (
            "SOP-PUMP-001 — Safe Startup, Shutdown and Emergency Isolation of Pumps. Version 3.2.\n"
            "Scope: All P-class pumps including P101 and P102. Applies to startup, normal shutdown, and emergency "
            "isolation.\n"
            "Pre-start checks: confirm suction valve fully open, discharge valve cracked, lube oil level above sight "
            "glass mid-line, mechanical seal flush pressure within 0.2 to 0.5 barg of stuffing box.\n"
            "Vibration management: a vibration baseline must be captured within the first 5 minutes of operation. "
            "Any Level-1 alarm or Level-2 trip deviation must trigger immediate work-order creation and engineering "
            "review. Level-2 alerts must NEVER be logged as 'watch' items.\n"
            "Emergency isolation: close suction and discharge isolation valves; activate ESD level 2; ensure flare "
            "header relief; notify control room and fire & safety.\n"
            "References: OISD-150, OISD-178, Factory Act §41.\n"
        ),
    },
    {
        "filename": "OmegaRefinery_Audit_Report_OISD178_2024.txt",
        "doc_type": "Audit Report",
        "text": (
            "External audit report — OISD-178 (Plant Maintenance & Inspection) — Omega Refinery, 2024.\n"
            "Overall posture: Partially compliant (72/100). Key finding: PM escalation gap on rotating equipment. "
            "INC-2024-018 (P101 seal failure) traced to an unescalated 2023 Level-2 vibration alert (INC-2023-042). "
            "Recommendation: Mandatory work-order creation on Level-2 vibration alerts for all P-class pumps; "
            "quarterly seal-face inspection; condition-based monitoring rollout. Cross-reference SOP-PUMP-001 v3.2.\n"
            "Other findings: PESO Rule 9 — naphtha tank T501 dyke breathing valve inspection records out of date. "
            "Factory Act §41 — pressure equipment register up to date; competent person certification current.\n"
        ),
    },
    {
        "filename": "OmegaRefinery_Lessons_Learned_2024.txt",
        "doc_type": "Lessons Learned",
        "text": (
            "Lessons learned — 2024.\n"
            "1. Unescalated Level-2 vibration alerts precede 78% of catalogued pump seal failures. Treat every "
            "Level-2 alert as a work order, never as a watch item.\n"
            "2. Online lube oil quality sensors give 4-6 weeks of lead time on bearing failures.\n"
            "3. OISD-178 findings must be traced to a graph node (asset + document + CAPA). PDF-only closures are fake.\n"
            "4. HX101 fouling signatures are seasonal — watch outlet temperature drift and inter-stage delta-P during "
            "monsoon crude blends.\n"
            "5. Compressor anti-surge margins drift after recalibration — add automated self-test.\n"
        ),
    },
]


# ------------ Seed runner ------------

DEFAULT_VECTOR_NS = "tenant_1_1"  # OMEGA REFINERY org_id=1 plant_id=1 — also used for graph
DEFAULT_GRAPH_NS = "tenant_1_1"


def _seed_documents_to_vector_and_graph():
    """Embed seed text documents into the default-tenant namespace and add to graph."""
    for d in DEMO_DOCUMENTS:
        chunks = chunking.chunk_text(d["text"])
        ids, docs_list, metas = [], [], []
        for idx, ch in enumerate(chunks):
            ids.append(f"seed-{d['filename']}-{idx}-{uuid.uuid4().hex[:6]}")
            docs_list.append(ch)
            metas.append({"source": d["filename"], "doc_type": d["doc_type"], "chunk_index": idx})
        if ids:
            vector_store.add(ids, docs_list, metas, namespace=DEFAULT_VECTOR_NS)
        # add a graph node for the document
        graph_store.add_node(f"DOC:{d['filename']}", type="Document", label=d["filename"], doc_type=d["doc_type"], namespace=DEFAULT_GRAPH_NS)


def _seed_graph_relationships():
    ns = DEFAULT_GRAPH_NS
    # Asset nodes
    for a in ASSETS:
        graph_store.add_node(a["tag"], type="Asset", label=a["tag"], name=a["name"], asset_type=a["asset_type"], criticality=a["criticality"], namespace=ns)
    # Asset-to-asset CONNECTED_TO / FEEDS
    for src, dst, rel in CONNECTIONS:
        graph_store.add_edge(src, dst, rel, namespace=ns)
        graph_store.add_edge(src, dst, "CONNECTED_TO", namespace=ns)
    # Incidents
    for i in INCIDENTS:
        graph_store.add_node(i["incident_id"], type="Incident", label=i["incident_id"], severity=i["severity"], title=i["title"], namespace=ns)
        graph_store.add_edge(i["incident_id"], i["asset_tag"], "FAILED_IN", namespace=ns)
    # SOPs
    for s in SOPS:
        graph_store.add_node(s["sop_id"], type="SOP", label=s["sop_id"], title=s["title"], asset_type=s["asset_type"], namespace=ns)
        for a in ASSETS:
            if a["asset_type"] == s["asset_type"]:
                graph_store.add_edge(a["tag"], s["sop_id"], "GOVERNED_BY", namespace=ns)
    # Regulations
    for r in REGULATIONS:
        graph_store.add_node(r["code"], type="Regulation", label=r["code"], body=r["body"], title=r["title"], namespace=ns)
    # Doc -> Asset / Incident / SOP / Regulation links (anchor demo doc to P101 story)
    p101_doc_anchors = [
        ("DOC:OmegaRefinery_Incident_Report_INC-2024-018.txt", "INC-2024-018", "REPORTS"),
        ("DOC:OmegaRefinery_Incident_Report_INC-2024-018.txt", "P101", "REFERENCES"),
        ("DOC:OmegaRefinery_Incident_Report_INC-2024-018.txt", "SOP-PUMP-001", "REFERENCES"),
        ("DOC:OmegaRefinery_Incident_Report_INC-2024-018.txt", "OISD-178", "REFERENCES"),
        ("DOC:OmegaRefinery_Maintenance_Log_2023-2024.txt", "P101", "REFERENCES"),
        ("DOC:OmegaRefinery_SOP_PUMP_001.txt", "SOP-PUMP-001", "DEFINES"),
        ("DOC:OmegaRefinery_SOP_PUMP_001.txt", "P101", "REFERENCES"),
        ("DOC:OmegaRefinery_SOP_PUMP_001.txt", "OISD-178", "CITES"),
        ("DOC:OmegaRefinery_Audit_Report_OISD178_2024.txt", "OISD-178", "REPORTS"),
        ("DOC:OmegaRefinery_Audit_Report_OISD178_2024.txt", "P101", "REFERENCES"),
        ("DOC:OmegaRefinery_Lessons_Learned_2024.txt", "P101", "REFERENCES"),
        ("DOC:OmegaRefinery_Lessons_Learned_2024.txt", "HX101", "REFERENCES"),
    ]
    for src, dst, rel in p101_doc_anchors:
        graph_store.add_edge(src, dst, rel, namespace=ns)
    # Incident triggered chain
    graph_store.add_edge("INC-2023-042", "INC-2024-018", "TRIGGERED", namespace=ns)
    # Inspector / engineer nodes
    for person, role in [("Eng. Ramesh Kumar", "Reliability Lead"), ("Eng. Priya Nair", "Compliance Owner"), ("Eng. David Mathew", "Field Engineer")]:
        graph_store.add_node(person, type="Person", label=person, role=role, namespace=ns)
    graph_store.add_edge("Eng. Ramesh Kumar", "P101", "MAINTAINED_BY", namespace=ns)
    graph_store.add_edge("Eng. Priya Nair", "OISD-178", "OWNS", namespace=ns)
    graph_store.add_edge("Eng. David Mathew", "HX101", "INSPECTED_IN", namespace=ns)


def run_seed():
    """Seed SQL only if empty; always re-seed in-memory vector store + graph if empty,
    so an in-memory ChromaDB fallback gets repopulated on each restart."""
    Base.metadata.create_all(engine)
    db: Session = SessionLocal()
    try:
        sql_seeded = False
        # Tag every row with the default OMEGA REFINERY tenant
        OWNED = {"org_id": 1, "plant_id": 1}
        if db.query(Asset).count() == 0:
            for a in ASSETS:
                db.add(Asset(**a, **OWNED))
            for i in INCIDENTS:
                db.add(Incident(**i, **OWNED))
            for s in SOPS:
                db.add(SOP(**s, **OWNED))
            for r in REGULATIONS:
                db.add(Regulation(**r, **OWNED, industry_id="refinery"))
            for w in WORK_ORDERS:
                db.add(WorkOrder(**w, **OWNED))
            for e in TIMELINE_EVENTS:
                db.add(TimelineEvent(**e, **OWNED))
            for art in KNOWLEDGE_ARTICLES:
                db.add(KnowledgeArticle(**art, **OWNED))
            for d in DEMO_DOCUMENTS:
                db.add(Document(filename=d["filename"], doc_type=d["doc_type"], page_count=1,
                                chunk_count=len(chunking.chunk_text(d["text"])),
                                entities={}, status="Processed", **OWNED))
            db.commit()
            sql_seeded = True

        # Graph is persisted to disk; only seed if the default tenant's graph is empty.
        if graph_store.stats(namespace=DEFAULT_GRAPH_NS)["nodes"] == 0:
            _seed_graph_relationships()

        # Vector store: re-seed if the default tenant's collection is empty.
        if vector_store.count(namespace=DEFAULT_VECTOR_NS) == 0:
            _seed_documents_to_vector_and_graph()

        return sql_seeded
    finally:
        db.close()


if __name__ == "__main__":
    seeded = run_seed()
    print("Seeded." if seeded else "Already seeded.")
