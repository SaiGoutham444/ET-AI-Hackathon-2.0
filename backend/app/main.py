from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .seed.omega_refinery import run_seed
from .seed.tenant_bootstrap import ensure_default_tenant
from .seed.schema_migrations import run_migrations
from .routers import (
    documents,
    plant_gpt,
    graph,
    assets,
    maintenance,
    compliance,
    incidents,
    dashboard,
    digital_twin,
    timeline,
    simulator,
    lessons,
    sops,
    workflows,
    auth,            # ← new: JWT login/refresh/me
    organizations,   # ← new: register, /me, /industry-config, /industries
    admin,           # ← new: org-admin invite/plants/roles/audit-log
    exports,         # ← new: CSV + CAR-PDF exports
    notifications as notifications_router,  # ← new: SSE + recent poll
)

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    Base.metadata.create_all(engine)
    try:
        changes = run_migrations()
        if changes:
            print(f"[startup] schema migrations applied: {changes}")
    except Exception as e:
        print(f"[startup] migration warning: {e}")
    try:
        seeded = run_seed()
        print(f"[startup] {'seeded demo dataset' if seeded else 'demo dataset already present'}")
    except Exception as e:
        print(f"[startup] seed warning: {e}")
    try:
        info = ensure_default_tenant()
        print(f"[startup] default tenant ready — org_id={info['org_id']} plant_id={info['plant_id']}")
        print(f"[startup] demo credentials: {info['admin_email']} / {info['admin_password']}")
        if info.get("regulations_backfilled"):
            print(f"[startup] industry regs backfilled: {info['regulations_backfilled']}")
        if info.get("starter_packs_backfilled"):
            print(f"[startup] starter packs backfilled: {info['starter_packs_backfilled']}")
    except Exception as e:
        # Print the traceback rather than swallow — silent swallow hid two
        # separate NameError bugs during Days 3-4.
        import traceback
        print(f"[startup] tenant bootstrap warning: {type(e).__name__}: {e}")
        traceback.print_exc()


@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "plant": settings.plant_name,
        "version": "1.0.0",
        "tagline": "Ask Anything About Your Plant",
        "multi_tenant": True,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "plant": settings.plant_name, "multi_tenant": True}


for r in (
    auth.router,
    organizations.router,
    admin.router,
    exports.router,
    notifications_router.router,
    documents.router,
    plant_gpt.router,
    graph.router,
    assets.router,
    maintenance.router,
    compliance.router,
    incidents.router,
    dashboard.router,
    digital_twin.router,
    timeline.router,
    simulator.router,
    lessons.router,
    sops.router,
    workflows.router,
):
    app.include_router(r)
