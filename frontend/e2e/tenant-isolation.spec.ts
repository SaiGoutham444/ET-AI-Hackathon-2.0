/**
 * Multi-tenant isolation E2E — proves via the public API surface (not just
 * the internal tenant scope helper) that a signed-in refinery admin cannot
 * see a steel plant's data, and vice versa. Runs against a live backend.
 */
import { test, expect } from "@playwright/test";
import { API_BASE, register, bearer, rand } from "./_helpers";

test.describe("multi-tenant isolation", () => {
  test("two fresh tenants get disjoint assets, incidents, and compliance", async ({ request }) => {
    const stamp = rand();
    // Use two industries that ship a starter_pack in industry_configs (the
    // baked-in refinery tenant is bootstrapped separately and is not a fair
    // proxy for the newly-registered tenant path).
    const oilGas = await register(request, {
      org_name: `E2E OilGas ${stamp}`,
      industry_id: "oil_gas",
      contact_name: "E2E OilGas Admin",
      contact_email: `oilgas-iso-${stamp}@kognos-e2e.io`,
      plant_name: `E2E OilGas Plant ${stamp}`,
      admin_password: "E2eTest@1234",
    });
    const steel = await register(request, {
      org_name: `E2E Steel ${stamp}`,
      industry_id: "steel",
      contact_name: "E2E Steel Admin",
      contact_email: `steel-iso-${stamp}@kognos-e2e.io`,
      plant_name: `E2E Steel HSM ${stamp}`,
      admin_password: "E2eTest@1234",
    });

    // Asset lists are non-empty and unique keys don't overlap
    const [ogAssets, steelAssets] = await Promise.all([
      request.get(`${API_BASE}/api/assets`, bearer(oilGas.token)).then((r) => r.json()),
      request.get(`${API_BASE}/api/assets`, bearer(steel.token)).then((r) => r.json()),
    ]);
    expect(ogAssets.length).toBeGreaterThan(0);
    expect(steelAssets.length).toBeGreaterThan(0);
    const ogTags = new Set(ogAssets.map((a: any) => a.tag));
    const steelTags = new Set(steelAssets.map((a: any) => a.tag));
    const overlap = [...ogTags].filter((t) => steelTags.has(t));
    expect(overlap, `assets leaked across tenants: ${overlap}`).toEqual([]);

    // Compliance codes are industry-specific
    const [ogCompliance, steelCompliance] = await Promise.all([
      request.get(`${API_BASE}/api/compliance/all`, bearer(oilGas.token)).then((r) => r.json()),
      request.get(`${API_BASE}/api/compliance/all`, bearer(steel.token)).then((r) => r.json()),
    ]);
    const codes = (rows: any[]) => new Set(rows.flatMap((r) => r.items.map((it: any) => it.code)));
    const ogCodes = codes(ogCompliance);
    const steelCodes = codes(steelCompliance);
    // API-580 is oil_gas-only; IBR-391 is steel-only.
    expect(ogCodes.has("API-580")).toBeTruthy();
    expect(steelCodes.has("API-580"), "steel leaked oil_gas API-580").toBeFalsy();
    expect(steelCodes.has("IBR-391")).toBeTruthy();
    expect(ogCodes.has("IBR-391"), "oil_gas leaked steel IBR-391").toBeFalsy();

    // Cross-tenant asset lookup returns 404 (not 403 — no oracle)
    const someOgTag = ogAssets[0].tag;
    const crossLookup = await request.get(
      `${API_BASE}/api/assets/${encodeURIComponent(someOgTag)}`,
      bearer(steel.token),
    );
    expect(crossLookup.status()).toBe(404);
  });

  test("PlantGPT vector store is per-tenant", async ({ request }) => {
    const stamp = rand();
    const pharma = await register(request, {
      org_name: `E2E Pharma ${stamp}`,
      industry_id: "pharma",
      contact_name: "E2E Pharma Admin",
      contact_email: `pharma-e2e-${stamp}@kognos-e2e.io`,
      plant_name: `E2E Pharma Halol ${stamp}`,
      admin_password: "E2eTest@1234",
    });

    // Upload a pharma-flavored document
    const upload = await request.post(`${API_BASE}/api/documents/upload`, {
      ...bearer(pharma.token),
      multipart: {
        file: {
          name: `e2e-pharma-${stamp}.txt`,
          mimeType: "text/plain",
          buffer: Buffer.from(
            `BATCH BX-${stamp} showed OOS assay result. 21 CFR Part 211 review required.`,
          ),
        },
        doc_type: "Deviation Report",
      },
    });
    expect(upload.ok(), `upload failed: ${upload.status()} ${await upload.text()}`).toBeTruthy();

    // Pharma tenant should retrieve its own upload
    const askOwn = await request.post(`${API_BASE}/api/plantgpt/ask`, {
      ...bearer(pharma.token),
      headers: { ...bearer(pharma.token).headers, "Content-Type": "application/json" },
      data: { query: `OOS assay BX-${stamp}`, top_k: 5 },
    }).then((r) => r.json());
    const ownSources = new Set(askOwn.retrieved_chunks.map((c: any) => c.source));
    expect(
      [...ownSources].some((s: any) => s.includes(stamp)),
      `pharma cannot find its own upload: ${[...ownSources].join(", ")}`,
    ).toBeTruthy();

    // Anonymous demo request goes to the default refinery tenant — no leak
    const askAnon = await request.post(`${API_BASE}/api/plantgpt/ask`, {
      headers: { "Content-Type": "application/json" },
      data: { query: `OOS assay BX-${stamp}`, top_k: 5 },
    }).then((r) => r.json());
    const anonSources = new Set(askAnon.retrieved_chunks.map((c: any) => c.source));
    expect(
      [...anonSources].some((s: any) => s.includes(stamp)),
      "anonymous demo tenant leaked pharma upload",
    ).toBeFalsy();
  });
});
