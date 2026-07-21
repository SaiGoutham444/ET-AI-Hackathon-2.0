"""Test fixtures — session-scoped fresh SQLite + in-memory vector/graph + all
four demo tenants (refinery via bootstrap, plus steel/pharma/oil_gas via
the public /organizations/register endpoint).

Every test runs against the same isolated stack; tests are read-mostly and
don't need per-test rollback. Assertions must never mutate state that a
later test relies on."""
from __future__ import annotations
import os
import shutil
import tempfile
from pathlib import Path

import pytest

# ── Redirect app state to a temp dir BEFORE importing anything from `app` ──
_TMPROOT = Path(tempfile.mkdtemp(prefix="kognos-tests-"))
(_TMPROOT / "chroma").mkdir(parents=True, exist_ok=True)
(_TMPROOT / "uploads").mkdir(parents=True, exist_ok=True)
os.environ["DB_URL"] = f"sqlite:///{_TMPROOT / 'test.db'}"
os.environ["CHROMA_PATH"] = str(_TMPROOT / "chroma")
os.environ["GRAPH_PATH"] = str(_TMPROOT / "graph.json")
os.environ["UPLOADS_PATH"] = str(_TMPROOT / "uploads")
# Disable LLM by default in tests — deterministic synthesizer only
os.environ["USE_LLM"] = "false"

# Now safe to import the app
from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _startup_hook():
    """Force FastAPI startup hooks to run (they don't fire until first request).
    Using TestClient as a context manager triggers them."""
    with TestClient(app) as boot_client:
        # Warm the app; the startup hook seeds refinery + default users
        boot_client.get("/api/health")
        yield
    # Best-effort cleanup
    try:
        shutil.rmtree(_TMPROOT, ignore_errors=True)
    except Exception:
        pass


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


# ── Token fixtures ─────────────────────────────────────────────────

def _login(client: TestClient, email: str, password: str) -> str:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login failed for {email}: {r.status_code} {r.text}"
    return r.json()["access_token"]


def _register_if_needed(client: TestClient, payload: dict) -> str:
    """Register a tenant if the email isn't taken; return the admin's access token."""
    r = client.post("/api/organizations/register", json=payload)
    if r.status_code == 409:
        return _login(client, payload["contact_email"], payload["admin_password"])
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    return r.json()["access_token"]


@pytest.fixture(scope="session")
def refinery_token(client) -> str:
    # Default tenant bootstrapped on startup — just login
    return _login(client, "admin@omega.demo", "Admin@1234")


@pytest.fixture(scope="session")
def steel_token(client) -> str:
    return _register_if_needed(client, {
        "org_name": "VSP Steel Test", "industry_id": "steel",
        "contact_name": "Rajesh T", "contact_email": "steel@test.demo",
        "plant_name": "VSP HSM Test",
        "plant_location_city": "Visakhapatnam", "plant_location_state": "AP",
        "admin_password": "Steel@1234", "employee_count": 1200,
    })


@pytest.fixture(scope="session")
def pharma_token(client) -> str:
    return _register_if_needed(client, {
        "org_name": "Sun Pharma Test", "industry_id": "pharma",
        "contact_name": "Dr Test", "contact_email": "pharma@test.demo",
        "plant_name": "Halol Test Plant",
        "plant_location_city": "Halol", "plant_location_state": "Gujarat",
        "admin_password": "Pharma@1234", "employee_count": 800,
    })


@pytest.fixture(scope="session")
def oil_gas_token(client) -> str:
    return _register_if_needed(client, {
        "org_name": "Reliance Test", "industry_id": "oil_gas",
        "contact_name": "Vikram T", "contact_email": "og@test.demo",
        "plant_name": "Jamnagar Test",
        "plant_location_city": "Jamnagar", "plant_location_state": "Gujarat",
        "admin_password": "OilGas@1234", "employee_count": 5000,
    })


@pytest.fixture(scope="session")
def all_tokens(refinery_token, steel_token, pharma_token, oil_gas_token) -> dict:
    return {
        "refinery": refinery_token,
        "steel": steel_token,
        "pharma": pharma_token,
        "oil_gas": oil_gas_token,
    }


# ── Small helper for HTTP-with-token calls ─────────────────────────

def hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
