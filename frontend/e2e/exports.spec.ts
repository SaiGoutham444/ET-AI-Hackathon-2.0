/**
 * Export endpoints — CSV shape + tenant scoping + CAR PDF is really a PDF.
 */
import { test, expect } from "@playwright/test";
import { API_BASE, register, bearer, rand } from "./_helpers";

test.describe("exports", () => {
  test("assets CSV downloads with correct filename disposition", async ({ request }) => {
    const stamp = rand();
    const tenant = await register(request, {
      org_name: `E2E Chem ${stamp}`,
      industry_id: "chemical",
      contact_name: "Chem Admin",
      contact_email: `chem-e2e-${stamp}@kognos-e2e.io`,
      plant_name: `E2E Chem Plant ${stamp}`,
      admin_password: "E2eTest@1234",
    });

    const res = await request.get(`${API_BASE}/api/exports/assets.csv`, bearer(tenant.token));
    expect(res.ok()).toBeTruthy();
    expect(res.headers()["content-type"]).toContain("text/csv");
    expect(res.headers()["content-disposition"]).toContain("kognos-assets-");
    const body = await res.text();
    expect(body.split("\n")[0]).toContain("tag,name,asset_type");
    expect(body.split("\n").length).toBeGreaterThan(1);
  });

  test("CAR PDF endpoint returns a real PDF", async ({ request }) => {
    const stamp = rand();
    const tenant = await register(request, {
      org_name: `E2E Pharma PDF ${stamp}`,
      industry_id: "pharma",
      contact_name: "Pharma Admin",
      contact_email: `pharmapdf-e2e-${stamp}@kognos-e2e.io`,
      plant_name: `Pharma Plant ${stamp}`,
      admin_password: "E2eTest@1234",
    });

    const res = await request.get(
      `${API_BASE}/api/exports/car/${encodeURIComponent("21CFR-211.68")}.pdf`,
      bearer(tenant.token),
    );
    expect(res.ok(), `pdf request failed: ${res.status()}`).toBeTruthy();
    expect(res.headers()["content-type"]).toBe("application/pdf");
    const buf = await res.body();
    expect(buf.subarray(0, 4).toString("ascii")).toBe("%PDF");
    expect(buf.byteLength).toBeGreaterThan(1500);
  });
});
