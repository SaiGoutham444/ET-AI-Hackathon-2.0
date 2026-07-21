# KOGNOS Enterprise — Hackathon Pitch Deck

> Paste each block into your slide tool. Every slide has a title, 3–4 bullets max, and a speaker note.

---

## Slide 1 · Title
**KOGNOS Enterprise**
The Industrial Knowledge Operating System
ET AI Hackathon 2026 · Problem Statement 8

*Speaker note:* Team name, member names. 15 seconds.

---

## Slide 2 · The problem
- Plants run on tribal knowledge — SOPs, incident logs, audit binders scattered across shared drives.
- Answering "why did P101 fail?" takes an engineer 45+ minutes of PDF paging.
- Regulators want traceable evidence trails — not tribal knowledge.
- Every industry is different, but every plant has the same information gap.

*Speaker note:* Land the pain in one line: "The knowledge exists, it just can't be reached in time."

---

## Slide 3 · Our answer
- **KOGNOS** is a multi-tenant SaaS platform that turns plant documents into a **grounded, cited, industry-native GraphRAG brain**.
- One codebase serves **8 industries** — refinery, steel, oil & gas, pharma, food, automotive, power, chemical.
- Adding a 9th industry is a **JSON file**, not a code change.

*Speaker note:* "This isn't a chatbot — it's a knowledge OS."

---

## Slide 4 · Architecture
- **FastAPI + SQLAlchemy** — 20+ routers, JWT auth, per-tenant SQL scope helper.
- **ChromaDB** with per-tenant collections; **NetworkX** with per-tenant graph namespaces.
- **Ollama LLM** (optional) + local sentence-transformers embeddings + deterministic fallback.
- **React 18 + TypeScript + Tailwind** — CSS-variable theming driven by industry config.

*Speaker note:* Emphasize physical isolation: a signed-in steel admin's requests hit `tenant_2_2` collections, never `tenant_1_1`.

---

## Slide 5 · Multi-tenant isolation
- **SQL**: `scope(query, Model, tenant)` filter on every read.
- **Vector**: `chroma_collection = f"tenant_{org_id}_{plant_id}"` — separate collections.
- **Graph**: per-tenant NetworkX graph with its own persistence file.
- **Enforced by tests**: 46 pytest assertions block cross-tenant leaks on every commit.

*Speaker note:* "Isolation isn't a convention — it's a test suite."

---

## Slide 6 · Industry-aware AI
- Each tenant's LLM system prompt is built from `industry_config.get_config(tenant.industry_id)`.
- Refinery answers cite OISD-178 / PESO-9. Pharma answers cite 21 CFR / Schedule M. Steel cites IBR-391.
- **Terminology overrides**: `useTerm("Asset")` returns "Equipment" for refineries, "Line" for food plants, "Station" for automotive.
- **Prohibited cross-terms**: pharma system prompt refuses to say "blast furnace."

*Speaker note:* One demo query → four different, industry-appropriate answers.

---

## Slide 7 · Compliance Corrective Actions (CAR)
- Auto-generate a signed-off CAR from any regulation gap.
- Priority-coded, structured JSON — routes into a CMMS or ships to an auditor.
- **PDF export** with corrective-action table, verification method, supporting docs.
- Every CAR is industry-aware — its prompt cites the tenant's primary regulator.

*Speaker note:* Show the printed PDF. This is the artifact the auditor takes home.

---

## Slide 8 · Real-time admin & audit
- Org-admin console: invite users, add plants, change roles, deactivate.
- **Every action** publishes to a tenant-scoped SSE stream.
- **Notification bell** in the header shows live events — no refresh.
- Full audit log with 402 quota enforcement (max_users, max_plants) baked in.

*Speaker note:* "SaaS control plane is table stakes — we ship it."

---

## Slide 9 · Test coverage
- **46 pytest tests** (backend) — tenant isolation, admin gating, exports, notifications, LLM ctx.
- **4 Playwright specs** (frontend) — full signup flow, admin invite → login → role change, PDF export, UI smoke.
- Deterministic fixtures — same output every run, no LLM required for CI.

*Speaker note:* "Not `it works on my machine` — it's `CI proves it works on every commit`."

---

## Slide 10 · What's different from a wrapper
- **Grounded**: retrieved chunks + graph evidence + confidence scoring, not raw LLM output.
- **Multi-tenant**: SaaS-ready with physical isolation on day one, not "we'll add it later."
- **Industry-native**: system prompts, terminology, compliance rules, KPIs vary per tenant.
- **Auditable**: every admin action logged and streamed. Every answer cites its sources.

*Speaker note:* Contrast with "ChatGPT + PDF upload" — that's a toy; this is production.

---

## Slide 11 · Roadmap
- Q1 — real Postgres per-tenant schemas, Redis pub/sub for SSE.
- Q2 — 4 more industries (mining, cement, textiles, water). Config-only.
- Q3 — CMMS connectors (SAP PM, Maximo) for two-way sync of work orders + assets.
- Q4 — Voice mode for shop-floor engineers. On-premise deployment package.

*Speaker note:* Show that the platform is not "done" — it's ready for scale.

---

## Slide 12 · Ask
- 20 days from problem statement to a working multi-tenant SaaS.
- Live demo now — pick any of the 8 industries and we'll register a new tenant on stage.
- Codebase, tests, and demo runbook all in the repo.

*Speaker note:* End on confidence: "Ask us anything about the code."
