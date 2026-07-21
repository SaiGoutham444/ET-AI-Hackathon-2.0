# KOGNOS E2E — Playwright multi-tenant tests

## Prerequisites
- Backend running at `http://localhost:8088` (or set `API_BASE`).
- Frontend Vite dev server at `http://localhost:5180` (only required by `ui-smoke.spec.ts`; set `BASE_URL`).

## First-time install
```bash
cd frontend
npm install
npx playwright install chromium
```

## Run
```bash
npm run test:e2e           # headless, all specs
npm run test:e2e:headed    # visible browser
npm run test:e2e:ui        # interactive Playwright UI
```

## What each spec covers
- `tenant-isolation.spec.ts` — Two fresh tenants get disjoint assets/incidents/compliance; cross-tenant lookups return 404; PlantGPT vector store is per-tenant; anonymous demo tenant never sees signed-in uploads.
- `admin-flow.spec.ts` — org_admin invites a user, invitee logs in with the returned temp password, engineer role is 403 on admin routes, role change lands in both audit-log and notifications.
- `exports.spec.ts` — CSV filename disposition + header row; CAR PDF is a real PDF (starts with `%PDF`, >1500 bytes).
- `ui-smoke.spec.ts` — Landing renders CTA, register page shows all 8 industries from the config directory, login form rejects wrong password.

Backends can be seeded/reset independently; specs use random-suffixed emails so re-runs never collide.
