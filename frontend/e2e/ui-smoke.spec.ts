/**
 * UI smoke — landing page renders, register CTA is present, register page
 * shows the industry picker with all 8 industries. Requires Vite dev server.
 */
import { test, expect } from "@playwright/test";
import { API_BASE } from "./_helpers";

test("landing → register flow shows all 8 industries", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: /onboard your plant/i })).toBeVisible();

  await page.goto("/register");
  // The industry endpoint drives the picker
  const industries = await page.request.get(`${API_BASE}/api/organizations/industries`).then((r) => r.json());
  expect(industries.length).toBeGreaterThanOrEqual(8);
  for (const industry of industries) {
    await expect(page.getByText(industry.name, { exact: true }).first()).toBeVisible();
  }
});

test("login page has a valid form and rejects wrong credentials", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("button", { name: /sign in/i })).toBeVisible();

  await page.getByLabel(/email/i).fill("admin@omega.demo");
  await page.getByLabel(/^password/i).fill("WRONG");
  await page.getByRole("button", { name: /sign in/i }).click();

  await expect(page.getByText(/invalid email or password/i)).toBeVisible({ timeout: 6000 });
});
