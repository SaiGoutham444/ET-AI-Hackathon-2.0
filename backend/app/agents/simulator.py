from __future__ import annotations
from sqlalchemy.orm import Session
from ..models import Asset
from ..services import graph_store
from ..schemas import SimulationResult


CRIT_DOWNTIME = {"High": 72.0, "Medium": 36.0, "Low": 12.0}
LOSS_PER_HOUR = {"High": 28000.0, "Medium": 12000.0, "Low": 4000.0}


def simulate(tag: str, db: Session, org_id: int = 1, plant_id: int = 1) -> SimulationResult:
    asset = (
        db.query(Asset)
          .filter(Asset.org_id == org_id, Asset.plant_id == plant_id, Asset.tag == tag)
          .first()
    )
    ns = f"tenant_{org_id}_{plant_id}"
    impacted = graph_store.downstream_impact(tag, max_depth=2, namespace=ns)
    affected = []
    for n in impacted:
        if n["attrs"].get("type") not in ("Asset", "Incident", "SOP", "Regulation"):
            continue
        affected.append({
            "tag": n["node"],
            "type": n["attrs"].get("type"),
            "via": n["via"],
            "relation": n["relation"],
            "depth": n["depth"],
        })

    crit = asset.criticality if asset else "Medium"
    downtime = CRIT_DOWNTIME.get(crit, 36.0)
    asset_count_multiplier = 1.0 + 0.15 * sum(1 for a in affected if a["type"] == "Asset")
    downtime *= asset_count_multiplier
    loss = downtime * LOSS_PER_HOUR.get(crit, 12000.0)

    risk_level = "Critical" if crit == "High" else ("High" if asset_count_multiplier > 1.3 else "Medium")

    actions = [
        f"Isolate {tag} and verify upstream/downstream block valves",
        "Switch to standby train if available; otherwise initiate controlled rate cut",
        "Mobilize seal kit, bearing kit, and gasket spares from central warehouse",
        "Notify HSE & compliance — log per OISD-178 reporting timeline",
        "Open incident bridge; assign RCA lead within 2 hours",
    ]
    cascade = (
        f"{tag} ({crit} criticality) failure propagates through "
        f"{sum(1 for a in affected if a['type']=='Asset')} connected assets, "
        f"estimated downtime {downtime:.0f} h, production loss ${loss:,.0f}."
    )

    return SimulationResult(
        asset_tag=tag,
        affected_assets=affected[:20],
        estimated_downtime_hours=round(downtime, 1),
        production_loss_usd=round(loss, 0),
        risk_level=risk_level,
        recommended_actions=actions,
        cascade_summary=cascade,
    )
