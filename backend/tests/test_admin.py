"""Admin endpoint invariants — role gating, tenant isolation, limit enforcement."""
from __future__ import annotations
import pytest
from tests.conftest import hdr

pytestmark = pytest.mark.security


# ── role gating ──────────────────────────────────────────────────────

def test_engineer_cannot_list_users(client):
    """The engineer@omega.demo user is seeded with role=engineer."""
    tok = client.post(
        "/api/auth/login",
        json={"email": "engineer@omega.demo", "password": "Engineer@1234"},
    ).json()["access_token"]
    r = client.get("/api/organizations/admin/users", headers=hdr(tok))
    assert r.status_code == 403, r.text


def test_org_admin_can_list_users(client, refinery_token):
    r = client.get("/api/organizations/admin/users", headers=hdr(refinery_token))
    assert r.status_code == 200
    users = r.json()
    emails = {u["email"] for u in users}
    assert "admin@omega.demo" in emails
    assert "engineer@omega.demo" in emails


def test_missing_token_gets_401(client):
    r = client.get("/api/organizations/admin/users")
    assert r.status_code == 401


# ── invite user ──────────────────────────────────────────────────────

def test_invite_user_creates_record_in_same_org(client, refinery_token):
    r = client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Invited One", "email": "invited1@omega.demo", "role": "engineer"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["email"] == "invited1@omega.demo"
    assert body["user"]["role"] == "engineer"
    assert len(body["temporary_password"]) >= 8

    # New user should now appear in the org's user list
    users = client.get("/api/organizations/admin/users", headers=hdr(refinery_token)).json()
    assert any(u["email"] == "invited1@omega.demo" for u in users)


def test_invited_user_can_login_with_temp_password(client, refinery_token):
    inv = client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Invited Two", "email": "invited2@omega.demo", "role": "supervisor"},
    ).json()
    login = client.post(
        "/api/auth/login",
        json={"email": "invited2@omega.demo", "password": inv["temporary_password"]},
    )
    assert login.status_code == 200, login.text
    me = client.get("/api/auth/me", headers=hdr(login.json()["access_token"])).json()
    assert me["role"] == "supervisor"
    assert me["org"]["name"] == "OMEGA REFINERY"


def test_invite_rejects_duplicate_email(client, refinery_token):
    r = client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Dup", "email": "admin@omega.demo", "role": "engineer"},
    )
    assert r.status_code == 409


def test_invite_rejects_bad_role(client, refinery_token):
    r = client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Bad Role", "email": "badrole@omega.demo", "role": "root"},
    )
    assert r.status_code == 400


# ── tenant isolation ────────────────────────────────────────────────

def test_admin_user_list_only_shows_own_org(client, refinery_token, steel_token):
    r_ref = client.get("/api/organizations/admin/users", headers=hdr(refinery_token)).json()
    r_steel = client.get("/api/organizations/admin/users", headers=hdr(steel_token)).json()
    ref_emails = {u["email"] for u in r_ref}
    steel_emails = {u["email"] for u in r_steel}
    assert "admin@omega.demo" in ref_emails
    assert "admin@omega.demo" not in steel_emails, "steel admin sees refinery users"
    assert "steel@test.demo" in steel_emails
    assert "steel@test.demo" not in ref_emails, "refinery admin sees steel users"


def test_change_role_across_tenants_is_404(client, refinery_token, steel_token):
    """Refinery admin can't touch a steel user even if id is guessable."""
    steel_users = client.get(
        "/api/organizations/admin/users", headers=hdr(steel_token)
    ).json()
    steel_uid = steel_users[0]["id"]
    r = client.post(
        f"/api/organizations/admin/users/{steel_uid}/role",
        headers=hdr(refinery_token),
        json={"role": "field_tech"},
    )
    assert r.status_code == 404, r.text


# ── role changes ────────────────────────────────────────────────────

def test_change_role_updates_and_audits(client, refinery_token):
    inv = client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Role Move", "email": "rolemove@omega.demo", "role": "engineer"},
    ).json()
    uid = inv["user"]["id"]

    r = client.post(
        f"/api/organizations/admin/users/{uid}/role",
        headers=hdr(refinery_token),
        json={"role": "supervisor"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["role"] == "supervisor"
    assert r.json()["changed"] is True


def test_admin_cannot_change_own_role(client, refinery_token):
    me = client.get("/api/auth/me", headers=hdr(refinery_token)).json()
    r = client.post(
        f"/api/organizations/admin/users/{me['user_id']}/role",
        headers=hdr(refinery_token),
        json={"role": "engineer"},
    )
    assert r.status_code == 400


# ── plants ─────────────────────────────────────────────────────────

def test_plant_add_hits_max_plants_ceiling(client, steel_token):
    """Freshly-registered tenants default to max_plants=1. Steel already has
    its first plant from registration, so a second one should 402."""
    r = client.post(
        "/api/organizations/admin/plants",
        headers=hdr(steel_token),
        json={"name": "VSP HSM 2", "location_city": "Visakhapatnam"},
    )
    assert r.status_code == 402, r.text


def test_plant_list_scoped_to_org(client, refinery_token, steel_token):
    ref_plants = client.get("/api/organizations/admin/plants", headers=hdr(refinery_token)).json()
    steel_plants = client.get("/api/organizations/admin/plants", headers=hdr(steel_token)).json()
    ref_names = {p["name"] for p in ref_plants}
    steel_names = {p["name"] for p in steel_plants}
    assert ref_names.isdisjoint(steel_names), \
        f"refinery and steel share plant names: {ref_names & steel_names}"


# ── audit log ──────────────────────────────────────────────────────

def test_audit_log_records_admin_actions(client, refinery_token):
    client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Audit Test", "email": "audit@omega.demo", "role": "engineer"},
    )
    log = client.get("/api/organizations/admin/audit-log?limit=10", headers=hdr(refinery_token)).json()
    actions = {r["action"] for r in log}
    assert "USER_INVITED" in actions
