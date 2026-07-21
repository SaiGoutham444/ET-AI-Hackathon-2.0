# KOGNOS Enterprise — The Industrial Knowledge OS

ET AI Hackathon 2026 · Problem Statement 8

A **multi-tenant SaaS** platform that turns plant documents — SOPs, incidents, audits, maintenance logs — into a **grounded, cited, industry-native GraphRAG brain**. Not a chatbot. Every answer cites retrieved chunks, graph evidence, and confidence.

> **Refinery** is our deep-dive demo; the platform ships with **8 industries** out of the box (refinery, steel, oil & gas, pharma, food, automotive, power, chemical) — each with its own vocabulary, KPIs, compliance rules, and starter data.

---

## Quick start

### Backend (port `:8088`)
```bash
cd backend
python -m venv .venv && .venv\Scripts\activate      # PowerShell
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8088 --reload
```

Startup will:
1. Create SQLite schema at `backend/data/industrial_brain.db`.
2. Run idempotent ALTER TABLE migrations (safe on existing DBs).
3. Bootstrap OMEGA REFINERY as default tenant (`org_id=1, plant_id=1`).
4. Seed refinery demo data (assets, incidents, SOPs, work orders).

**Demo credentials**:
- `admin@omega.demo / Admin@1234` — org_admin
- `engineer@omega.demo / Engineer@1234` — engineer

### Frontend (port `:5180`)
```bash
cd frontend
npm install
npm run dev
```

Or run both together via `run.ps1` in the project root.

---

## What's in the box

### Platform surface
| Surface | Path | Notes |
|---|---|---|
| Landing | `/` | CTA to onboard, sign in, or open demo console |
| Register org | `/register` | 4-step wizard; picks industry, creates tenant + admin user |
| Login | `/login` | JWT session, industry theme loads on success |
| Dashboard | `/dashboard` | KPIs, incident trend, industry-onboarding banner |
| PlantGPT | `/plantgpt` | Grounded Q&A with sources + graph evidence |
| Knowledge Graph | `/graph` | Interactive NetworkX view of assets/incidents/SOPs |
| Upload Center | `/upload` | Drag-drop with SSE ingestion progress |
| Maintenance | `/maintenance` | Fleet health, RUL, predictive risk |
| Compliance | `/compliance` | Per-body scoring, CAR generator, PDF export |
| Incident Analyzer | `/incidents` | RCA with 5-Whys + fishbone + timeline |
| Digital Twin | `/twin` | Live asset health layout |
| Timeline Explorer | `/timeline` | Chronological event feed |
| Failure Simulator | `/simulator` | What-if scenarios per asset |
| Lessons Learned | `/lessons` | Pattern mining across incidents |
| Agentic Workflows | `/workflows` | Multi-step autonomous investigations |
| Executive View | `/executive` | Board-level rollup |
| **Admin Console** | `/admin` | org_admin only — invites, plants, audit log |

### Multi-tenant plumbing
- **JWT auth** (HS256, 1h access + 7d refresh, bcrypt rounds=12).
- **TenantContext dataclass** threaded through every request.
- **Per-tenant physical isolation**:
  - SQL: `scope(query, Model, tenant)` filter on every read.
  - Vector: ChromaDB collection = `tenant_{org_id}_{plant_id}`.
  - Graph: NetworkX MultiDiGraph namespaced per tenant.
- **Industry-aware LLM**: system prompt built from `industry_configs/<id>/config.json` — regulator, primary regs, acronyms, terminology overrides, prohibited cross-terms.

### Industry configuration packages
Each `industry_configs/<id>/config.json` ships:
- `equipment_categories` (with tag_pattern regexes)
- `vocabulary` (acronyms, synonyms, prohibited_cross_terms)
- `compliance_framework` (primary_regulator + regulations)
- `kpi_definitions`
- `terminology_overrides` (drives `useTerm()` on frontend)
- `demo_queries` (populates onboarding chips)
- `regulations_seed` (auto-seeds per-tenant compliance rows on registration)
- `starter_pack` (auto-seeds assets, incidents, SOPs, WOs, timeline events, knowledge articles)

### Admin surface (`/api/organizations/admin`)
- `GET /users` · `POST /users/invite` · `POST /users/{id}/role` · `POST /users/{id}/deactivate`
- `GET /plants` · `POST /plants` (optional starter-pack seed for new plants)
- `GET /audit-log`
- Every action publishes to the tenant's SSE notification stream.

### Exports (`/api/exports`)
- CSV: assets, incidents, compliance, work-orders, sops, audit-log — all tenant-scoped.
- PDF: `car/{regulation_code}.pdf` — reportlab-rendered Corrective Action Record.

### Notifications (`/api/notifications`)
- `GET /recent` — JSON poll.
- `GET /stream` — SSE stream with `?token=` fallback (EventSource can't set Authorization). Per-tenant ring buffer + backlog on connect + 20s heartbeats.

---

## Testing

### Backend
```bash
cd backend
python -m pytest -q
```
**46 tests** covering:
- Tenant isolation (24) — SQL scope, vector/graph namespaces, cross-tenant 404, industry-scoped compliance.
- Admin surface (14) — role gating, invite → login, role change, max_plants ceiling, tenant isolation of admin list.
- Exports (6) — CSV shape, filename disposition, cross-tenant CSV isolation, CAR PDF magic bytes.
- Notifications (2) — invite fires event, tenant-scoped delivery.

### Frontend E2E
```bash
cd frontend
npm install
npx playwright install chromium
npm run test:e2e
```
4 Playwright specs — see `frontend/e2e/README.md`.

---

## Layout

```
backend/
├── app/
│   ├── agents/            # LLM-facing agents (plant_gpt, rca, compliance_car, ...)
│   ├── routers/           # 20+ FastAPI routers, all tenant-aware
│   ├── services/          # auth, industry_config, tenant_namespace, notifications, ...
│   ├── seed/              # tenant_bootstrap, industry_regulations, industry_starter_pack
│   ├── models.py          # SQLAlchemy tenant-scoped models
│   └── main.py            # startup: migrate → seed → mount routers
├── industry_configs/      # 8 industry packages (JSON)
├── tests/                 # pytest — 46 tests
└── data/                  # SQLite + Chroma + graph persistence

frontend/
├── src/
│   ├── pages/             # Dashboard, PlantGPT, RegisterOrganizationPage, AdminPage, ...
│   ├── components/        # Sidebar, NotificationBell, RequireAuth, ...
│   └── lib/               # auth, industry, notifications, api
├── e2e/                   # Playwright specs
└── playwright.config.ts

DEMO_SCRIPT.md             # 3-minute demo runbook
PPT_CONTENT.md             # Copy-paste slide deck
ARCHITECTURE.md            # System architecture diagrams
```

---

## Deployment notes

- **No Docker required** — pure `pip install` + `npm install`.
- **SQLite by default** — swap DB_URL for Postgres when scaling.
- **Ollama optional** — `USE_LLM=false` falls back to a deterministic synthesizer for offline demos.
- **CORS**: dev server allows the Vite origin. Set `ALLOWED_ORIGINS` env var for production.
- **JWT secret**: set `JWT_SECRET_KEY` in production; dev bootstrap uses a randomized key at first startup.

---

## Environment variables
- `DB_URL` — default `sqlite:///data/industrial_brain.db`
- `CHROMA_PATH` — default `data/chroma`
- `GRAPH_PATH` — default `data/graph.json`
- `UPLOADS_PATH` — default `data/uploads`
- `USE_LLM` — `true|false` (default `false`)
- `OLLAMA_URL` — default `http://localhost:11434`
- `OLLAMA_MODEL` — default `llama3.1:8b`
- `JWT_SECRET_KEY` — required in production, auto-generated in dev

---

## License
Hackathon submission — see LICENSE.
