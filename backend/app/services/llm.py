from __future__ import annotations
import json
import re
import httpx
from ..config import settings


def _try_ollama(prompt: str, system: str | None = None, temperature: float = 0.2, timeout: float = 30.0) -> str | None:
    if not settings.use_llm:
        return None
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "system": system or "",
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": 4096},
    }
    for model in (settings.ollama_model, settings.ollama_fallback_model):
        payload["model"] = model
        try:
            with httpx.Client(timeout=timeout) as client:
                r = client.post(f"{settings.ollama_url}/api/generate", json=payload)
                if r.status_code == 200:
                    return r.json().get("response", "").strip()
        except Exception:
            continue
    return None


INDUSTRIAL_SYSTEM = (
    "You are PlantGPT, the Industrial Brain AI. "
    "You answer questions about plant assets, incidents, maintenance, compliance, and SOPs. "
    "Use the supplied CONTEXT and GRAPH_EVIDENCE strictly. "
    "Cite asset tags, incident IDs, SOP IDs, and regulation codes inline when they appear. "
    "Respond as concise, structured engineering analysis. Never invent facts."
)


def _industry_system(industry_ctx: dict | None) -> str:
    """Add tenant-specific vocabulary + regulator so a signed-in steel org gets
    IBR/OISD-105 flavored answers and a pharma org gets 21 CFR / Schedule M."""
    if not industry_ctx:
        return INDUSTRIAL_SYSTEM
    parts = [INDUSTRIAL_SYSTEM]
    ind_name = industry_ctx.get("industry_name")
    org_name = industry_ctx.get("org_name")
    if ind_name or org_name:
        target = f"{org_name} ({ind_name})" if org_name and ind_name else (org_name or ind_name)
        parts.append(f"You are answering for {target}.")
    regs = industry_ctx.get("regulations") or []
    regulator = industry_ctx.get("primary_regulator")
    if regs:
        parts.append(
            f"Primary regulations for this plant: {', '.join(regs[:8])}. "
            "Prefer these codes when citing compliance."
        )
    if regulator:
        parts.append(f"Primary regulator: {regulator}.")
    acronyms = industry_ctx.get("acronyms") or {}
    if acronyms:
        pairs = "; ".join(f"{k}={v}" for k, v in list(acronyms.items())[:10])
        parts.append(f"Common local acronyms: {pairs}.")
    terminology = industry_ctx.get("terminology_overrides") or {}
    if terminology:
        pairs = "; ".join(f"say '{v}' instead of '{k}'" for k, v in terminology.items())
        parts.append(f"Terminology: {pairs}.")
    prohibited = industry_ctx.get("prohibited_cross_terms") or []
    if prohibited:
        parts.append(
            f"Do not use terms from other industries: {', '.join(prohibited[:6])}."
        )
    return " ".join(parts)


def generate_answer(
    query: str,
    chunks: list[dict],
    graph_evidence: dict,
    related_assets: list[str],
    industry_ctx: dict | None = None,
) -> tuple[str, float]:
    ctx = "\n\n".join(
        f"[{i+1}] ({c['meta'].get('source','doc')}) {c['doc']}" for i, c in enumerate(chunks[:6])
    )
    nodes = ", ".join(n["id"] for n in graph_evidence.get("nodes", [])[:12]) or "(none)"
    edges = "; ".join(
        f"{e['source']} -[{e.get('relation','REL')}]-> {e['target']}"
        for e in graph_evidence.get("edges", [])[:18]
    ) or "(none)"
    prompt = (
        f"QUERY: {query}\n\n"
        f"CONTEXT:\n{ctx}\n\n"
        f"GRAPH_NODES: {nodes}\n"
        f"GRAPH_EDGES: {edges}\n"
        f"RELATED_ASSETS: {', '.join(related_assets) or '(none)'}\n\n"
        "Produce a clear engineering answer in 5-9 bullet points. "
        "Start with a one-line direct answer. End with a 'Confidence: X/100' line."
    )
    out = _try_ollama(prompt, _industry_system(industry_ctx))
    if out:
        conf = 0.78
        m = re.search(r"confidence[:\s]*([\d.]+)\s*/\s*100", out, re.IGNORECASE)
        if m:
            try:
                conf = max(0.0, min(1.0, float(m.group(1)) / 100.0))
            except Exception:
                pass
        return out, conf
    return _deterministic_answer(query, chunks, graph_evidence, related_assets)


_STOP = {
    "the","a","an","is","are","was","were","be","been","being","of","to","in","on","at","for","with",
    "by","from","as","that","this","these","those","it","its","and","or","but","if","not","do","does",
    "did","what","why","how","when","where","which","who","whom","whose","can","could","should","would",
    "will","may","might","i","we","you","they","he","she","my","our","your","their","them","me","us",
    "show","tell","give","find","list","about","over","under","into","up","down","out","off","any","all",
}


def _keywords(text: str) -> list[str]:
    toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-_]+", text.lower())
    return [t for t in toks if t not in _STOP and len(t) > 2]


def _highlight(text: str, kws: list[str]) -> str:
    """Wrap query keywords in markdown bold so the user sees they matched."""
    if not kws:
        return text
    out = text
    for k in sorted(set(kws), key=len, reverse=True):
        out = re.sub(rf"(?i)\b({re.escape(k)})\b", r"**\1**", out, count=2)
    return out


def _deterministic_answer(query: str, chunks: list[dict], graph_evidence: dict, related_assets: list[str]) -> tuple[str, float]:
    """Demo-safe fallback when no LLM is reachable. Answer is driven by retrieved
    chunks (so uploaded content surfaces), with light domain templates added ONLY
    when chunks don't already cover the topic."""
    kws = _keywords(query)
    q = query.lower()
    bullets: list[str] = []

    # 1) Direct answer line — content-driven, not canned.
    if chunks:
        top_source = chunks[0]["meta"].get("source", "plant records")
        if related_assets:
            bullets.append(
                f"Direct answer: drawing on **{top_source}** and {len(chunks)} retrieved chunks, the asset most relevant to your query is **{related_assets[0]}**."
            )
        else:
            bullets.append(
                f"Direct answer: synthesizing from **{top_source}** and {len(chunks)} retrieved document chunks (no specific asset tagged)."
            )
    else:
        bullets.append("Direct answer: no documents matched your query — try uploading more material or asking about a tagged asset (e.g. P101).")

    # 2) The actual content of the top retrieved chunks — verbatim with keyword highlights.
    for c in chunks[:4]:
        snippet = c["doc"]
        # try to find the sentence containing the most keyword hits
        if kws and len(snippet) > 340:
            sents = re.split(r"(?<=[.!?])\s+", snippet)
            scored = [(sum(1 for k in kws if k in s.lower()), s) for s in sents]
            scored.sort(key=lambda x: -x[0])
            picked = " ".join(s for _, s in scored[:3]) or snippet[:340]
            snippet = picked
        if len(snippet) > 360:
            snippet = snippet[:357] + "..."
        snippet = _highlight(snippet, kws)
        src = c["meta"].get("source", "document")
        score = c.get("score", 0.0)
        bullets.append(f"From **{src}** (relevance {score:.2f}): {snippet}")

    # 3) Graph evidence summary.
    if graph_evidence.get("edges"):
        rels = []
        for e in graph_evidence["edges"][:6]:
            rels.append(f"{e['source']} *{e.get('relation','REL')}* {e['target']}")
        bullets.append("Graph evidence: " + "; ".join(rels) + ".")

    # 4) Domain framing — only add when chunks did NOT already address the topic.
    chunk_blob = " ".join(c["doc"].lower() for c in chunks)
    extras: list[str] = []
    if ("fail" in q or "why" in q) and "failure" not in chunk_blob and "seal" not in chunk_blob:
        extras.append("Failure-chain reasoning template: vibration alert → bearing overheating → delayed maintenance → seal failure → emergency shutdown.")
    if ("maintenance" in q or "plan" in q) and "preventive" not in chunk_blob and "pm" not in chunk_blob:
        extras.append("Generic maintenance pattern: vibration trending weekly, lube checks monthly, seal inspection quarterly, full overhaul annually.")
    if ("compliance" in q or "audit" in q or "oisd" in q or "peso" in q) and "oisd" not in chunk_blob and "factory act" not in chunk_blob:
        extras.append("Compliance posture (generic): OISD covers maintenance & fire protection; Factory Act §41 covers pressure equipment; PESO covers storage of petroleum.")
    if ("sop" in q or "shutdown" in q or "startup" in q) and "sop" not in chunk_blob:
        extras.append("SOP framing: refer to SOP-PUMP-001 family for startup/shutdown; vibration alerts must always be escalated to a work order.")
    bullets.extend(extras)

    # 5) If a docs page link is meaningful, give a final pointer.
    if chunks:
        sources_seen = {c["meta"].get("source", "") for c in chunks}
        bullets.append("Sources cited above: " + ", ".join(s for s in sources_seen if s) + ".")

    answer = "\n".join(f"- {b}" for b in bullets)

    # Confidence: scales with retrieval score AND keyword overlap of top chunk.
    top_score = chunks[0]["score"] if chunks else 0.0
    overlap = 0.0
    if chunks and kws:
        first_text = chunks[0]["doc"].lower()
        hits = sum(1 for k in kws if k in first_text)
        overlap = min(1.0, hits / max(3, len(kws)))
    confidence = max(0.35, min(0.92, 0.45 + 0.4 * top_score + 0.25 * overlap))
    if not chunks:
        confidence = 0.25
    return answer + f"\n\nConfidence: {int(confidence*100)}/100", confidence


def summarize(text: str, max_words: int = 120) -> str:
    out = _try_ollama(
        f"Summarize the following plant document in <= {max_words} words, preserving asset tags, dates, and incident IDs:\n\n{text}",
        INDUSTRIAL_SYSTEM,
    )
    if out:
        return out
    words = re.findall(r"\S+", text)
    return " ".join(words[:max_words]) + ("..." if len(words) > max_words else "")
