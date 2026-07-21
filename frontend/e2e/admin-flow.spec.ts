/**
 * Admin flow — invite user, invited user logs in, role change, audit log,
 * SSE notification for the invite. Tests the whole Day 13/15/17 surface end-to-end.
 */
import { test, expect } from "@playwright/test";
import { API_BASE, register, login, bearer, rand } from "./_helpers";

test.describe("admin surface", () => {
  test("org admin invites → invitee logs in → role change lands in audit + notifications", async ({ request }) => {
    const stamp = rand();
    const adminEmail = `oil-admin-${stamp}@kognos-e2e.io`;
    const inviteeEmail = `oil-invitee-${stamp}@kognos-e2e.io`;

    const oilGas = await register(request, {
      org_name: `E2E OilGas ${stamp}`,
      industry_id: "oil_gas",
      contact_name: "OilGas Admin",
      contact_email: adminEmail,
      plant_name: `E2E OilGas Plant ${stamp}`,
      admin_password: "E2eTest@1234",
    });

    // 1. Engineer role is rejected from admin routes
    const invite = await request.post(
      `${API_BASE}/api/organizations/admin/users/invite`,
      {
        ...bearer(oilGas.token),
        headers: { ...bearer(oilGas.token).headers, "Content-Type": "application/json" },
        data: { name: "Invitee One", email: inviteeEmail, role: "engineer" },
      },
    );
    if (!invite.ok()) {
      throw new Error(`invite failed: ${invite.status()} — ${await invite.text()}`);
    }
    const inviteBody = await invite.json();
    expect(inviteBody.temporary_password.length).toBeGreaterThan(8);

    // 2. Invitee logs in with the temp password
    const inviteeSession = await login(request, inviteeEmail, inviteBody.temporary_password);
    expect(inviteeSession.user.role).toBe("engineer");
    expect(inviteeSession.org.name).toBe(`E2E OilGas ${stamp}`);

    // 3. Engineer role → 403 on admin route
    const forbidden = await request.get(
      `${API_BASE}/api/organizations/admin/users`,
      bearer(inviteeSession.token),
    );
    expect(forbidden.status()).toBe(403);

    // 4. Role change (engineer → supervisor)
    const change = await request.post(
      `${API_BASE}/api/organizations/admin/users/${inviteBody.user.id}/role`,
      {
        ...bearer(oilGas.token),
        headers: { ...bearer(oilGas.token).headers, "Content-Type": "application/json" },
        data: { role: "supervisor" },
      },
    );
    expect(change.ok()).toBeTruthy();
    expect((await change.json()).role).toBe("supervisor");

    // 5. Audit log records both events
    const audit = await request.get(
      `${API_BASE}/api/organizations/admin/audit-log?limit=20`,
      bearer(oilGas.token),
    ).then((r) => r.json());
    const actions = audit.map((r: any) => r.action);
    expect(actions).toContain("USER_INVITED");
    expect(actions).toContain("USER_ROLE_CHANGED");

    // 6. Notifications endpoint saw the invite
    const notif = await request.get(
      `${API_BASE}/api/notifications/recent?limit=50`,
      bearer(oilGas.token),
    ).then((r) => r.json());
    const events = notif.items.map((it: any) => it.event);
    expect(events).toContain("user.invited");
    expect(events).toContain("user.role_changed");
  });
});
