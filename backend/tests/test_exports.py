"""Exports — CSV shape, PDF is a real PDF, tenant scoping honored."""
from __future__ import annotations
import pytest
from tests.conftest import hdr

pytestmark = pytest.mark.smoke


def test_assets_csv_has_header_and_rows(client, refinery_token):
    r = client.get("/api/exports/assets.csv", headers=hdr(refinery_token))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    body = r.text.strip().splitlines()
    assert body[0].startswith("tag,name,asset_type")
    assert len(body) >= 2, "expected at least one asset row for refinery"


def test_incidents_csv_disposition_filename(client, refinery_token):
    r = client.get("/api/exports/incidents.csv", headers=hdr(refinery_token))
    assert r.status_code == 200
    assert "attachment" in r.headers["content-disposition"]
    assert "kognos-incidents-" in r.headers["content-disposition"]


def test_csv_scoping_between_tenants(client, refinery_token, steel_token):
    """Refinery's asset CSV must not contain steel's tags and vice versa."""
    r_ref = client.get("/api/exports/assets.csv", headers=hdr(refinery_token)).text
    r_steel = client.get("/api/exports/assets.csv", headers=hdr(steel_token)).text
    # Refinery seed includes P101; steel seed includes BFP-03
    assert "P101" in r_ref
    assert "P101" not in r_steel, "steel export leaked refinery's P101"
    assert "BFP-03" in r_steel
    assert "BFP-03" not in r_ref, "refinery export leaked steel's BFP-03"


def test_compliance_csv_is_industry_scoped(client, refinery_token, steel_token):
    ref = client.get("/api/exports/compliance.csv", headers=hdr(refinery_token)).text
    steel = client.get("/api/exports/compliance.csv", headers=hdr(steel_token)).text
    assert "OISD-178" in ref
    assert "OISD-178" not in steel
    assert "IBR-391" in steel
    assert "IBR-391" not in ref


def test_car_pdf_endpoint_returns_pdf(client, refinery_token):
    r = client.get("/api/exports/car/OISD-178.pdf", headers=hdr(refinery_token))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF-"), "response is not a PDF"
    assert len(r.content) > 1500, "PDF suspiciously small"


def test_car_pdf_unknown_regulation_404(client, refinery_token):
    r = client.get("/api/exports/car/NOPE-999.pdf", headers=hdr(refinery_token))
    assert r.status_code == 404
