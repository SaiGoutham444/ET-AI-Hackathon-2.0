/**
 * Shared helpers for Playwright E2E. All API calls hit the backend directly
 * via APIRequestContext so multi-tenant isolation assertions don't need to
 * wait on UI hydration.
 */
import { APIRequestContext, expect } from "@playwright/test";

export const API_BASE = process.env.API_BASE || "http://localhost:8088";

export async function register(
  api: APIRequestContext,
  payload: {
    org_name: string; industry_id: string;
    contact_name: string; contact_email: string;
    plant_name: string; admin_password: string;
    plant_location_city?: string; plant_location_state?: string;
    employee_count?: number;
  },
): Promise<{ token: string; user: any; org: any; plant: any }> {
  const res = await api.post(`${API_BASE}/api/organizations/register`, {
    data: payload,
    headers: { "Content-Type": "application/json" },
  });
  // Registration may 409 if a prior run left the email — fall back to login
  if (res.status() === 409) {
    return login(api, payload.contact_email, payload.admin_password);
  }
  expect(res.ok(), `register failed: ${res.status()} ${await res.text()}`).toBeTruthy();
  const body = await res.json();
  return { token: body.access_token, user: body.user, org: body.org, plant: body.plant };
}

export async function login(api: APIRequestContext, email: string, password: string) {
  const res = await api.post(`${API_BASE}/api/auth/login`, {
    data: { email, password },
    headers: { "Content-Type": "application/json" },
  });
  expect(res.ok(), `login failed: ${res.status()} ${await res.text()}`).toBeTruthy();
  const body = await res.json();
  return { token: body.access_token, user: body.user, org: body.org, plant: body.plant };
}

export function bearer(token: string) {
  return { headers: { Authorization: `Bearer ${token}` } };
}

/** Random suffix so repeat runs don't collide on email. */
export function rand(): string {
  return Math.random().toString(36).slice(2, 8);
}
