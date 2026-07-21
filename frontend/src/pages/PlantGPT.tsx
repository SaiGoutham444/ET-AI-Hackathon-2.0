import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { Send, Sparkles, FileText } from "lucide-react";
import { api, AskResponse } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useIndustryConfig } from "../lib/industry";
import ConfidenceBadge from "../components/ConfidenceBadge";
import GraphCanvas from "../components/GraphCanvas";
import SourceDrawer from "../components/SourceDrawer";

type Msg = { role: "user" | "assistant"; content: string; payload?: AskResponse; query?: string };

const STOP = new Set(["the","a","an","is","are","was","were","be","of","to","in","on","at","for","with","by","from","as","that","this","it","and","or","but","if","not","do","does","did","what","why","how","when","where","which","who","whose","can","could","should","would","will","i","we","you","they","my","our","your","their","them","me","us","about","over","under","into","up","down","out","off","any","all","show","tell","give","find","list"]);

function keywordsOf(q: string): string[] {
  return Array.from(new Set((q.toLowerCase().match(/[a-z0-9][a-z0-9\-_]+/g) || []).filter((t) => !STOP.has(t) && t.length > 2)));
}

export default function PlantGPT() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [openSource, setOpenSource] = useState<{ filename: string; terms: string[] } | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const [search, setSearch] = useSearchParams();
  const auth = useAuth();
  const { config } = useIndustryConfig();
  const orgName = auth.org?.name || "OMEGA REFINERY";

  useEffect(() => {
    api.plantGpt.suggestions().then((r) => setSuggestions(r.items || [])).catch(() => {});
  }, []);

  // Auto-fire query when navigated with ?q= (e.g. from Dashboard onboarding chips)
  useEffect(() => {
    const q = search.get("q");
    if (q && !busy && messages.length === 0) {
      // Consume the param so a back-nav doesn't re-fire.
      search.delete("q");
      setSearch(search, { replace: true });
      send(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function send(q?: string) {
    const query = (q ?? input).trim();
    if (!query || busy) return;
    setMessages((m) => [...m, { role: "user", content: query }]);
    setInput("");
    setBusy(true);
    try {
      const payload = await api.plantGpt.ask(query, 5);
      setMessages((m) => [...m, { role: "assistant", content: payload.answer, payload, query }]);
    } catch (e: any) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${e.message || e}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs">PlantGPT • GraphRAG</div>
          <h1 className="text-3xl font-bold mt-1">Ask anything about {orgName}.</h1>
          {config?.industry_name && (
            <div className="text-[11px] text-slate-500 mt-0.5">
              {config.industry_name} vocabulary loaded ·{" "}
              {Object.keys(config.vocabulary?.acronyms ?? {}).length} acronyms indexed
            </div>
          )}
          <p className="text-slate-400 mt-1 text-sm">Every answer is grounded in retrieved documents and the live knowledge graph. Click any source to see the indexed chunks.</p>
        </div>
        <div className="flex gap-2">
          <span className="pill-cyan">Hybrid Retrieval</span>
          <span className="pill-violet">Graph Evidence</span>
          <span className="pill-green">Clickable Citations</span>
        </div>
      </header>

      <div className="grid lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 card flex flex-col h-[72vh]">
          <div ref={scrollRef} className="flex-1 overflow-y-auto pr-2 space-y-4">
            {messages.length === 0 && (
              <div className="h-full grid place-items-center text-center">
                <div className="max-w-md">
                  <Sparkles className="w-10 h-10 mx-auto text-cyan-300" />
                  <div className="mt-3 font-semibold text-slate-100">Start with a question</div>
                  <div className="mt-1 text-sm text-slate-400">Try one of the suggestions on the right, or type your own.</div>
                </div>
              </div>
            )}
            {messages.map((m, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
                className={m.role === "user" ? "ml-auto max-w-[80%]" : "mr-auto max-w-[90%]"}
              >
                {m.role === "user" ? (
                  <div className="rounded-2xl px-4 py-3 bg-gradient-to-r from-cyan-400 to-violet-500 text-ink-950 font-semibold shadow-glow">
                    {m.content}
                  </div>
                ) : (
                  <AssistantBubble msg={m} onOpenSource={(filename, terms) => setOpenSource({ filename, terms })} />
                )}
              </motion.div>
            ))}
            {busy && (
              <div className="mr-auto max-w-[90%] rounded-2xl px-4 py-3 bg-ink-800/80 border border-white/5">
                <div className="flex gap-1.5 items-center text-slate-400 text-sm">
                  <span className="h-2 w-2 rounded-full bg-cyan-400 animate-pulse" />
                  Retrieving graph evidence and synthesizing…
                </div>
              </div>
            )}
          </div>
          <div className="mt-4 flex gap-2">
            <input
              className="input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder="e.g. Why did Pump P101 fail?"
            />
            <button className="btn-primary px-4" onClick={() => send()} disabled={busy}>
              <Send className="w-4 h-4" />
              Ask
            </button>
          </div>
        </div>

        <div className="card h-fit">
          <div className="h-section mb-3">Suggested Queries</div>
          <div className="flex flex-col gap-2">
            {suggestions.map((s) => (
              <button key={s} className="text-left text-sm px-3 py-2 rounded-xl bg-ink-700/50 hover:bg-cyan-400/10 hover:text-cyan-200 transition" onClick={() => send(s)}>
                {s}
              </button>
            ))}
          </div>
          <div className="label-xs mt-5">How it works</div>
          <ul className="text-xs text-slate-400 mt-2 space-y-1 list-disc list-inside">
            <li>Retrieves top-K chunks via vector store</li>
            <li>Expands graph context from NetworkX</li>
            <li>Generates answer with citations & confidence</li>
            <li>Click a source pill to read the indexed chunks</li>
          </ul>
        </div>
      </div>

      <SourceDrawer
        filename={openSource?.filename || null}
        highlightTerms={openSource?.terms || []}
        onClose={() => setOpenSource(null)}
      />
    </div>
  );
}

function AssistantBubble({ msg, onOpenSource }: { msg: Msg; onOpenSource: (filename: string, terms: string[]) => void }) {
  const p = msg.payload;
  const terms = useMemo(() => keywordsOf(msg.query || ""), [msg.query]);
  return (
    <div className="rounded-2xl p-4 bg-ink-800/80 border border-white/5 space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Sparkles className="w-4 h-4 text-cyan-300" />
        <div className="font-semibold text-slate-100">PlantGPT</div>
        {p && <ConfidenceBadge value={p.confidence} />}
        {p?.latency_ms != null && <span className="pill-slate">{p.latency_ms} ms</span>}
        {p?.related_assets?.map((a) => <span key={a} className="pill-cyan">{a}</span>)}
      </div>
      <div className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap text-slate-200 leading-relaxed">
        {msg.content}
      </div>
      {p && p.sources?.length > 0 && (
        <div className="pt-2 border-t border-white/5">
          <div className="label-xs flex items-center gap-2"><FileText className="w-3.5 h-3.5" /> Sources — click to view chunks</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {p.sources.map((s) => (
              <button
                key={s.name}
                onClick={() => onOpenSource(s.name, terms)}
                className="pill-slate hover:bg-cyan-400/15 hover:text-cyan-200 hover:border-cyan-400/40 transition cursor-pointer"
                title={`Open ${s.name} · relevance ${s.score}`}
              >
                {s.name}
              </button>
            ))}
          </div>
        </div>
      )}
      {p && p.graph_evidence?.nodes?.length > 0 && (
        <div className="pt-2 border-t border-white/5">
          <div className="label-xs">Graph Evidence</div>
          <div className="mt-2">
            <GraphCanvas nodes={p.graph_evidence.nodes} edges={p.graph_evidence.edges} height={300} />
          </div>
        </div>
      )}
      {p && p.retrieved_chunks?.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer text-slate-400 hover:text-cyan-300">Show retrieved chunks ({p.retrieved_chunks.length})</summary>
          <div className="mt-2 space-y-2">
            {p.retrieved_chunks.map((c, i) => (
              <button
                key={i}
                onClick={() => onOpenSource(c.source, terms)}
                className="w-full text-left p-2 rounded-lg bg-ink-700/40 border border-white/5 hover:border-cyan-400/30"
              >
                <div className="text-[11px] text-slate-400">[{c.source}] score {c.score}</div>
                <div className="text-slate-300 mt-1">{c.text}</div>
              </button>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
