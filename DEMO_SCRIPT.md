# KOGNOS Enterprise — 3-Minute Demo Runbook

**Judges' takeaway**: this is a *platform*, not a demo. One codebase serves 8 industries; the refinery is our deep-dive.

## Pre-flight (do this 30 minutes before)
1. `run.ps1` in the project root brings up backend (`:8088`) + Vite dev (`:5180`).
2. Backend logs should end with:
   - `[startup] seeded demo dataset`
   - `[startup] default tenant ready — org_id=1 plant_id=1`
3. Open two browser windows, incognito. Sign in one as `admin@omega.demo / Admin@1234`. Leave the other on `/register`.
4. Have a small PDF ready to drag onto Upload Center (e.g. an incident report).
5. `python -m pytest -q` in `backend/` should show **46 passed**.

## Beat sheet — 3 minutes flat

### 00:00 — 00:20 · The problem
> "Every plant runs on tribal knowledge scattered across SOPs, incident logs, and audit binders.
> Answering *'why did P101 fail?'* today takes an engineer an hour of paging through PDFs.
> KOGNOS answers it in a second — grounded, cited, and enforceable."

### 00:20 — 00:50 · Multi-tenant onboarding (Window #2 — /register)
- Click **Onboard Your Plant** on the landing hero.
- Pick **Steel Plant** on the industry grid.
- Fill: `VSP Steel`, `Rajesh`, `judge-demo@vsp.test`, `VSP HSM`, city Visakhapatnam, employees 1200. Password `Judge@1234`.
- Hit **Create Organization**.

> "No manual setup. KOGNOS just spun up VSP Steel's tenant — its own vector store, graph namespace, IBR/OISD-105 compliance rules, and a starter pack of steel assets. The theme repainted for the industry. Adding a new industry is a config-only change — `industry_configs/steel/config.json`."

### 00:50 — 01:35 · The refinery brain (Window #1 — signed in as OMEGA)
- Show **Dashboard**: KPIs, incident trend, risk mix. Say "*all tenant-scoped*."
- Click a demo-query chip → lands on **PlantGPT**. Ask: *"Why did P101 fail?"*.
- On the answer: point at the confidence badge, source citations (click one — Source Drawer opens showing indexed chunks), and the **graph evidence** panel.

> "Every answer is grounded: retrieved chunks + graph traversal + cited sources. If retrieval scored low, confidence drops. No hallucination-shaped answers."

### 01:35 — 02:10 · Compliance CAR
- Nav to **Compliance Center**. Show OISD / Factory Act / PESO cards with per-body scoring.
- Click **Generate CAR** on OISD-178 → modal with structured Corrective Action Record.
- Click **PDF** next to it — a real, formatted PDF downloads. Open it briefly.

> "This is the artifact the auditor takes home. Priority, target date, corrective actions, verification method — auto-generated per regulation, industry-aware system prompt."

### 02:10 — 02:35 · Admin console + live notifications
- Nav to **Admin Console** (only visible because we're signed in as org_admin).
- Click **Invite user**, add `analyst-demo@omega.test` as engineer, submit. Copy the temp password.
- Watch the **bell in the sidebar** — a live notification appears via SSE stream, no refresh.
- Show the **Audit log** tab: the invite, the CAR generation, the registration are all recorded.

> "Every admin action is auditable, live-streamed, and tenant-scoped. Steel's admin never sees this event — proven in the pytest suite."

### 02:35 — 03:00 · The pitch
> "One codebase. Eight industries out of the box, adding a ninth is a JSON file.
> Multi-tenant with physical isolation across SQL, vector, and graph.
> 46 pytest tests + Playwright specs enforcing cross-tenant isolation on every commit.
> This is the operating system for industrial knowledge."

## Recovery from the demo demons
- **Login fails**: re-run backend startup (bootstrap idempotently reseeds OMEGA admin).
- **Empty PlantGPT**: default `USE_LLM=false` → deterministic synthesizer, still works.
- **SSE bell says Offline**: hard-refresh; EventSource sometimes wedges on Vite hot-reload.
- **Blank onboarding banner**: `demo_queries` missing in that industry JSON — pick another tenant.
