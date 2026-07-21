"""Notifications recent-poll — publish + read tenant-scoped events."""
from __future__ import annotations
import pytest
from tests.conftest import hdr

pytestmark = pytest.mark.smoke


def test_admin_invite_shows_up_in_recent(client, refinery_token):
    client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Notif Test", "email": "notif@omega.demo", "role": "engineer"},
    )
    r = client.get("/api/notifications/recent?limit=50", headers=hdr(refinery_token))
    assert r.status_code == 200
    events = {e["event"] for e in r.json()["items"]}
    assert "user.invited" in events


def test_notifications_are_tenant_scoped(client, refinery_token, steel_token):
    """Publishing to refinery must not leak to steel."""
    client.post(
        "/api/organizations/admin/users/invite",
        headers=hdr(refinery_token),
        json={"name": "Scope Test", "email": "scope@omega.demo", "role": "engineer"},
    )
    steel_items = client.get(
        "/api/notifications/recent?limit=50", headers=hdr(steel_token)
    ).json()["items"]
    emails = [it["payload"].get("email") for it in steel_items if it.get("payload")]
    assert "scope@omega.demo" not in emails, \
        "steel notification stream leaked refinery invite"
