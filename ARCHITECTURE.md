# Architecture — Industrial Brain AI

## 1. Layered view

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Frontend (React + Vite + TS + Tailwind + React Flow + Recharts)            │
│  Landing · Dashboard · PlantGPT · Knowledge Graph · Upload · Maintenance   │
│  Compliance · Incident Analyzer · Digital Twin · Timeline · Simulator      │
│  Lessons · Executive                                                        │
└────────────────────────────┬─────────────────────────────────────────────────┘
                             │  /api/*  (Vite proxy)
┌────────────────────────────▼─────────────────────────────────────────────────┐
│  FastAPI Backend                                                              │
│  Routers:  documents · plantgpt · graph · assets · maintenance · compliance  │
│            incidents · dashboard · twin · timeline · simulator · lessons     │
│  Agents :  Document Intelligence · KG · PlantGPT · Maintenance · Compliance  │
│            RCA · Lessons · Knowledge Preservation                             │
│  Services: pdf_parser · chunking · embeddings · vector_store · graph_store   │
│            llm · entity_extractor                                             │
└──────┬──────────────────┬──────────────────┬──────────────────┬──────────────┘
       │                  │                  │                  │
   ┌───▼────┐         ┌───▼────┐         ┌───▼─────┐        ┌───▼────────┐
   │ SQLite │         │ Chroma │         │NetworkX │        │ Ollama     │
   │ (SQL)  │         │ vector │         │  graph  │        │ Qwen 2.5 / │
   │ assets │         │ chunks │         │ JSON    │        │ Llama 3.1  │
   │ inc.,  │         └────────┘         └─────────┘        │ (optional) │
   │ sops…  │                                                └────────────┘
   └────────┘
```

## 2. Document ingestion pipeline

```
File ──► parse_any (PyMuPDF / python-docx / text)
       ──► chunk_text  (≈600 chars, 80 overlap, sentence-aware)
       ──► embed       (all-MiniLM-L6-v2 or hash fallback)
       ──► vector_store.add (ChromaDB / in-memory)
       ──► entity_extractor.extract (regex + spaCy)
       ──► graph_store: add DOC node + REFERENCES/REPORTS/DEFINES/CITES edges
       ──► Document row in SQLite
```

## 3. PlantGPT — Hybrid GraphRAG flow

```
            ┌── related_assets(query)  ──► graph_store.neighbors(depth=2)
query ──────┤                                              │
            └── vector_store.query(top_k=5)                ▼
                     │                              GRAPH_EVIDENCE
                     ▼                              (nodes, edges)
              retrieved_chunks ──────────► llm.generate_answer
                                            ├─ Ollama (Qwen / Llama)
                                            └─ Deterministic fallback
                                                    │
              answer · confidence · sources · graph_evidence · related_assets
```

## 4. Knowledge graph schema

Node types: `Asset`, `Incident`, `SOP`, `Regulation`, `Document`, `Person`.

Relationships:

| Relation | From → To |
| --- | --- |
| CONNECTED_TO / FEEDS / SUPPLIES / DRIVES | Asset → Asset |
| FAILED_IN | Incident → Asset |
| TRIGGERED | Incident → Incident |
| GOVERNED_BY | Asset → SOP |
| INSPECTED_IN | Person → Asset |
| MAINTAINED_BY | Person → Asset |
| REFERENCES / REPORTS / DEFINES / CITES | Document → (Asset/Incident/SOP/Regulation) |
| OWNS | Person → Regulation |

## 5. Storage choices

- **SQLite** for relational records (zero-setup, perfect for demo, swappable for PostgreSQL by changing `db_url`).
- **ChromaDB persistent** under `backend/data/chroma`.
- **graph.json** under `backend/data/graph.json`.
- **uploads/** for raw incoming files.

## 6. Resilience

Each external dependency has a fallback:

| Component | Primary | Fallback |
| --- | --- | --- |
| Embeddings | sentence-transformers | SHA-256 hash-bucket vectors |
| Vector DB | ChromaDB | In-memory cosine-similarity list |
| LLM | Ollama (Qwen 2.5 → Llama 3.1) | Deterministic structured synthesizer |
| PDF parse | PyMuPDF | Raw decode-as-text |

This is critical for hackathon judging — **the demo never breaks**.
