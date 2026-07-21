"""IndustryConfigService — loads industry packages from JSON files with TTL cache.
Matches blueprint Section E.6."""
from __future__ import annotations
import json
import time
from pathlib import Path
from typing import Dict, Any, List

CONFIG_ROOT = Path(__file__).resolve().parent.parent.parent / "industry_configs"
CACHE_TTL = 300  # seconds

_cache: dict[str, tuple[dict, float]] = {}


def available_industries() -> List[Dict[str, Any]]:
    """List all installed industry packages — used for registration dropdown
    and the platform admin view."""
    items: list[dict] = []
    for d in sorted(CONFIG_ROOT.iterdir()) if CONFIG_ROOT.exists() else []:
        if not d.is_dir() or d.name.startswith("_"):
            continue
        cfg_path = d / "config.json"
        if not cfg_path.exists():
            continue
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            items.append({
                "id": cfg.get("industry_id", d.name),
                "name": cfg.get("industry_name", d.name.title()),
                "tagline": cfg.get("tagline", ""),
                "icon": cfg.get("icon", "Factory"),
                "color_theme": cfg.get("color_theme", {"primary": "#0EA5E9", "accent": "#38BDF8"}),
                "version": cfg.get("version", "1.0.0"),
            })
        except Exception:
            continue
    return items


def get_config(industry_id: str, overrides: dict | None = None) -> Dict[str, Any]:
    """Load + cache one industry's config. Optional per-tenant overrides
    are deep-merged on top."""
    now = time.time()
    cached = _cache.get(industry_id)
    if cached and now - cached[1] < CACHE_TTL:
        cfg = json.loads(json.dumps(cached[0]))  # deep copy
    else:
        path = CONFIG_ROOT / industry_id / "config.json"
        if not path.exists():
            raise ValueError(f"Industry config not found: {industry_id}")
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        _cache[industry_id] = (json.loads(json.dumps(cfg)), now)

    if overrides:
        cfg = _deep_merge(cfg, overrides)
    return cfg


def _deep_merge(base: dict, overlay: dict) -> dict:
    out = dict(base)
    for k, v in overlay.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def reload_cache() -> None:
    """Hook for hot-reloading industry configs without restarting the server."""
    _cache.clear()
