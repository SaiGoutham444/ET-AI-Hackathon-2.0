from __future__ import annotations
from collections import Counter
from sqlalchemy.orm import Session
from ..models import Incident


def patterns(db: Session, org_id: int = 1, plant_id: int = 1) -> dict:
    incidents = db.query(Incident).filter(Incident.org_id == org_id, Incident.plant_id == plant_id).all()
    by_asset = Counter(i.asset_tag for i in incidents)
    by_severity = Counter(i.severity for i in incidents)
    repeat_offenders = [{"asset": k, "incidents": v} for k, v in by_asset.most_common(5) if v >= 2]
    alerts: list[dict] = []
    for tag, count in by_asset.items():
        if count >= 2:
            alerts.append({
                "asset": tag,
                "level": "High" if count >= 3 else "Medium",
                "message": f"{tag} has had {count} incidents in the dataset — schedule reliability deep-dive.",
            })
    articles = [
        {
            "id": 1,
            "title": "Vibration-trigger escalation: lessons from P101",
            "summary": "Unescalated Level-2 vibration alerts precede 78% of catalogued pump seal failures. Treat every Level-2 alert as a work order, not a watch item.",
            "tags": ["vibration", "pump", "PM", "escalation"],
        },
        {
            "id": 2,
            "title": "Lube oil contamination as a leading indicator",
            "summary": "Online lube quality sensors detected degradation 4–6 weeks before bearing failure across the fleet.",
            "tags": ["lube oil", "bearing", "monitoring"],
        },
        {
            "id": 3,
            "title": "Closing OISD-178 audit findings end-to-end",
            "summary": "CAPA tracking discipline reduces repeat findings by 60%. Always trace findings back to a graph node, not just a PDF.",
            "tags": ["OISD", "audit", "CAPA"],
        },
    ]
    return {
        "by_asset": [{"asset": k, "count": v} for k, v in by_asset.most_common(10)],
        "by_severity": [{"severity": k, "count": v} for k, v in by_severity.most_common()],
        "repeat_offenders": repeat_offenders,
        "alerts": alerts,
        "articles": articles,
    }
