import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright config for KOGNOS multi-tenant E2E.
 *
 * Backend must be running at API_BASE (default http://localhost:8088).
 * UI tests additionally need Vite dev server at BASE_URL (default http://localhost:5180).
 *
 * Run:
 *   npm run test:e2e            # headless
 *   npm run test:e2e:ui         # Playwright UI
 *   npm run test:e2e:headed     # headed
 */
const BASE_URL = process.env.BASE_URL || "http://localhost:5180";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  expect: { timeout: 5_000 },
  fullyParallel: false,          // notifications ring buffer is shared — keep serial
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: BASE_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
