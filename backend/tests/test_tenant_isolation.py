"""Cross-tenant isolation guarantees.

Every assertion here was proven manually via curl during Days 1-4.
This suite makes those proofs reproducible on every commit."""
from __future__ import annotations
import pytest
from tests.conftest import hdr

pytestmark = pytest.mark.tenant_isolation


# ── Setup — confirm all 4 tenants can log in ──────────────────────────

def test_all_four_tenants_authenticate(all_tokens):
    for name, tok in all_tokens.items():
        assert isinstance(tok, str) and len(tok) > 20, f"{name} has no valid token"


def test_me_returns_correct_tenant_context(client, all_tokens):
    """/api/auth/me returns the tenant that owns the token — never mixes them."""
    expected = {
        "refinery": ("OMEGA REFINERY", "refinery"),
        "steel":    ("VSP Steel Test", "steel"),
        "pharma":   ("Sun Pharma Test", "pharma"),
        "oil_gas":  ("Reliance Test", "oil_gas"),
    }
    for name, tok in all_tokens.items():
        r = client.get("/api/auth/me", headers=hdr(tok))
        assert r.status_code == 200, f"{name} /me failed: {r.text}"
        me = r.json()
        org_name, industry = expected[name]
        assert me["org"]["name"] == org_name, f"{name} sees wrong org: {me['org']['name']}"
        assert me["industry_id"] == industry, f"{name} sees wrong industry"


# ── Chroma / graph namespace derivation ───────────────────────────────

def test_each_tenant_has_a_unique_chroma_collection(client, all_tokens):
    collections = set()
    for tok in all_tokens.values():
        me = client.get("/api/auth/me", headers=hdr(tok)).json()
        collections.add(me["chroma_collection"])
    assert len(collections) == 4, f"tenants share collections: {collections}"


def test_each_tenant_has_a_unique_graph_namespace(client, all_tokens):
    namespaces = set()
    for tok in all_tokens.values():
        me = client.get("/api/auth/me", headers=hdr(tok)).json()
        namespaces.add(me["graph_namespace"])
    assert len(namespaces) == 4


# ── SQL router isolation (Day 2) ──────────────────────────────────────

@pytest.mark.parametrize("path", [
    "/api/assets", "/api/incidents", "/api/sops",
    "/api/maintenance/fleet", "/api/timeline", "/api/lessons/articles",
])
def test_every_sql_router_scopes_by_tenant(client, all_tokens, path):
    """Every list router must return per-tenant data. All 4 tenants seeded.
    Nobody's list should contain another tenant's items."""
    per_tenant = {}
    for name, tok in all_tokens.items():
        r = client.get(path, headers=hdr(tok))
        assert r.status_code == 200, f"{name} {path} → {r.status_code}"
        per_tenant[name] = r.json()

    # Assets/sops/etc — collect natural keys per tenant and prove disjoint
    def keys(rows):
        out = set()
        for row in rows:
            for k in ("tag", "incident_id", "sop_id", "id", "title"):
                if k in row:
                    out.add(str(row[k]))
                    break
        return out

    seen = {}
    for name, rows in per_tenant.items():
        for k in keys(rows):
            if k in seen and seen[k] != name:
                raise AssertionError(
                    f"{path}: key {k!r} appears in both {seen[k]!r} and {name!r}"
                )
            seen[k] = name


def test_cross_tenant_asset_lookup_returns_404(client, refinery_token, steel_token, pharma_token, oil_gas_token):
    """Refinery's P101 pump — steel/pharma/oil_gas must all 404."""
    r_owner = client.get("/api/assets/P101", headers=hdr(refinery_token))
    assert r_owner.status_code == 200, "refinery should own P101"

    for name, tok in [("steel", steel_token), ("pharma", pharma_token), ("oil_gas", oil_gas_token)]:
        r = client.get("/api/assets/P101", headers=hdr(tok))
        assert r.status_code == 404, f"{name} could see refinery's P101 (leak!)"


def test_cross_tenant_asset_lookup_reverse(client, refinery_token, steel_token):
    """Steel's BFP-03 — refinery must 404."""
    r_owner = client.get("/api/assets/BFP-03", headers=hdr(steel_token))
    assert r_owner.status_code == 200, "steel should own BFP-03"
    r_other = client.get("/api/assets/BFP-03", headers=hdr(refinery_token))
    assert r_other.status_code == 404, "refinery could see steel's BFP-03 (leak!)"


# ── PlantGPT vector-store isolation (Day 1) ──────────────────────────

def test_plantgpt_query_isolated_between_tenants(client, refinery_token, steel_token):
    """Refinery's P101 should be findable by refinery but not by steel."""
    q = {"query": "why did P101 fail", "top_k": 3}

    r_ref = client.post("/api/plantgpt/ask", headers=hdr(refinery_token), json=q).json()
    assert len(r_ref["retrieved_chunks"]) > 0, "refinery should find P101 chunks"

    r_steel = client.post("/api/plantgpt/ask", headers=hdr(steel_token), json=q).json()
    # Steel's collection has bfp03 content, not P101 — no chunk should be from refinery
    steel_sources = {c["source"].lower() for c in r_steel["retrieved_chunks"]}
    assert not any("omegarefinery" in s for s in steel_sources), \
        f"steel query returned refinery sources: {steel_sources}"


def test_plantgpt_finds_own_uploads(client, steel_token):
    """A doc uploaded by steel is retrievable by steel via PlantGPT."""
    files = {"file": ("bfp99_test.txt", b"Test steel doc: BFP-99 vibration alert OISD 105 IBR 391.", "text/plain")}
    up = client.post("/api/documents/upload", headers=hdr(steel_token),
                      files=files, data={"doc_type": "Maintenance Log"})
    assert up.status_code == 200, f"upload failed: {up.text}"

    r = client.post("/api/plantgpt/ask", headers=hdr(steel_token),
                     json={"query": "BFP-99 vibration", "top_k": 3}).json()
    sources = {c["source"] for c in r["retrieved_chunks"]}
    assert "bfp99_test.txt" in sources, f"steel can't retrieve its own upload: {sources}"


def test_uploaded_doc_invisible_to_other_tenants(client, steel_token, refinery_token):
    """After steel uploads a doc, refinery must not see it in queries."""
    files = {"file": ("steel_isolated.txt", b"Steel-only: BFP-77 has bearing 88 vibration issue.", "text/plain")}
    up = client.post("/api/documents/upload", headers=hdr(steel_token),
                      files=files, data={"doc_type": "Maintenance Log"})
    assert up.status_code == 200

    r = client.post("/api/plantgpt/ask", headers=hdr(refinery_token),
                     json={"query": "BFP-77 bearing 88", "top_k": 5}).json()
    for chunk in r["retrieved_chunks"]:
        assert chunk["source"] != "steel_isolated.txt", \
            "refinery retrieved steel's upload (vector-store leak!)"


# ── Graph isolation (Day 1) ─────────────────────────────────────────

def test_graph_stats_disjoint_between_tenants(client, all_tokens):
    """No two tenants should have the same node/edge counts on identical seed
    data — they'd only be equal if they're pointing at the same graph."""
    stats = {}
    for name, tok in all_tokens.items():
        r = client.get("/api/graph/stats", headers=hdr(tok))
        assert r.status_code == 200
        stats[name] = r.json()
    # Refinery has richer seed than steel/pharma/oil_gas
    assert stats["refinery"]["nodes"] > stats["steel"]["nodes"], \
        f"refinery graph should be larger than steel: {stats}"
    assert stats["refinery"]["nodes"] > stats["pharma"]["nodes"], stats
    assert stats["refinery"]["nodes"] > stats["oil_gas"]["nodes"], stats


def test_graph_node_owned_by_one_tenant_only(client, refinery_token, steel_token):
    """Refinery has P101 in its graph; steel's graph must not."""
    ref_graph = client.get("/api/graph/all", headers=hdr(refinery_token)).json()
    steel_graph = client.get("/api/graph/all", headers=hdr(steel_token)).json()

    ref_nodes = {n["id"] for n in ref_graph["nodes"]}
    steel_nodes = {n["id"] for n in steel_graph["nodes"]}

    assert "P101" in ref_nodes, "refinery graph missing P101"
    assert "P101" not in steel_nodes, "steel graph leaked refinery's P101"

    assert "BFP-03" in steel_nodes, "steel graph missing its own BFP-03"
    assert "BFP-03" not in ref_nodes, "refinery graph leaked steel's BFP-03"


# ── Compliance isolation (Day 3) ─────────────────────────────────────

def test_industry_regulations_isolated_between_tenants(client, refinery_token, steel_token, pharma_token):
    """Refinery regs (OISD-178, OISD-150) must not appear in steel/pharma."""
    ref_reports = client.get("/api/compliance/all", headers=hdr(refinery_token)).json()
    steel_reports = client.get("/api/compliance/all", headers=hdr(steel_token)).json()
    pharma_reports = client.get("/api/compliance/all", headers=hdr(pharma_token)).json()

    def all_codes(reports):
        return {item["code"] for r in reports for item in r["items"]}

    ref_codes = all_codes(ref_reports)
    steel_codes = all_codes(steel_reports)
    pharma_codes = all_codes(pharma_reports)

    assert "OISD-178" in ref_codes
    assert "OISD-178" not in steel_codes, "steel leaked refinery's OISD-178"
    assert "OISD-178" not in pharma_codes, "pharma leaked refinery's OISD-178"

    assert "IBR-391" in steel_codes
    assert "IBR-391" not in ref_codes, "refinery leaked steel's IBR-391"

    assert "SCHEDULE-M-5.1" in pharma_codes
    assert "SCHEDULE-M-5.1" not in ref_codes


def test_industry_config_endpoint_returns_own_industry(client, all_tokens):
    expected_industry = {
        "refinery": "refinery",
        "steel": "steel",
        "pharma": "pharma",
        "oil_gas": "oil_gas",
    }
    for name, tok in all_tokens.items():
        cfg = client.get("/api/organizations/industry-config", headers=hdr(tok)).json()
        assert cfg["industry_id"] == expected_industry[name], f"{name} got config for {cfg['industry_id']}"


# ── Dashboard KPIs isolated (Day 2) ─────────────────────────────────

def test_dashboard_kpis_isolated(client, all_tokens):
    """Each tenant's dashboard KPIs come from its own SQL rows only."""
    kpis = {}
    for name, tok in all_tokens.items():
        r = client.get("/api/dashboard/kpis", headers=hdr(tok))
        assert r.status_code == 200
        kpis[name] = r.json()
    # Refinery has different asset population, so avg_asset_health can't
    # possibly match any other tenant's coincidentally after Day 4 seed.
    # We assert at least the graph-node count differs (physical isolation proof).
    graphs = [kpis[n]["knowledge_graph_nodes"] for n in kpis]
    assert len(set(graphs)) >= 3, f"KPI graph nodes suspiciously identical: {kpis}"


# ── Anonymous access falls to default tenant (Day 1 contract) ───────

def test_anonymous_query_hits_default_refinery_tenant(client, refinery_token):
    """Backward-compat: unauthenticated `/plantgpt/ask` must see the default
    tenant's data so the existing public demo keeps working."""
    r = client.post("/api/plantgpt/ask", json={"query": "why did P101 fail", "top_k": 3}).json()
    assert len(r["retrieved_chunks"]) > 0
    sources = {c["source"] for c in r["retrieved_chunks"]}
    assert any("omegarefinery" in s.lower() for s in sources), \
        f"anonymous query didn't find refinery sources: {sources}"


# ── Auth invariants ──────────────────────────────────────────────────

def test_bad_token_gets_401(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer definitely.not.a.token"})
    assert r.status_code == 401


def test_no_token_on_authenticated_endpoint_gets_401(client):
    """/auth/me requires a valid token."""
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_login_with_wrong_password_returns_401(client):
    r = client.post("/api/auth/login", json={"email": "admin@omega.demo", "password": "WRONG"})
    assert r.status_code == 401
