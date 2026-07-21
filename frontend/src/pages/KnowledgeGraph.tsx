import { useEffect, useMemo, useState } from "react";
import GraphCanvas from "../components/GraphCanvas";
import { api } from "../lib/api";

const TYPE_FILTERS = ["All", "Asset", "Incident", "SOP", "Regulation", "Document", "Person"];

export default function KnowledgeGraph() {
  const [graph, setGraph] = useState<{ nodes: any[]; edges: any[] }>({ nodes: [], edges: [] });
  const [filter, setFilter] = useState("All");
  const [focus, setFocus] = useState<string | null>(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    if (focus) {
      api.graph.neighbors(focus, 2).then(setGraph).catch(() => {});
    } else {
      api.graph.all().then(setGraph).catch(() => {});
    }
  }, [focus]);

  const filtered = useMemo(() => {
    let nodes = graph.nodes;
    if (filter !== "All") nodes = nodes.filter((n) => (n.type || "") === filter);
    if (search.trim()) {
      const q = search.toLowerCase();
      nodes = nodes.filter((n) => n.id.toLowerCase().includes(q) || (n.label || "").toLowerCase().includes(q));
    }
    const ids = new Set(nodes.map((n) => n.id));
    const edges = graph.edges.filter((e) => ids.has(e.source) && ids.has(e.target));
    return { nodes, edges };
  }, [graph, filter, search]);

  const counts = useMemo(() => {
    const c: Record<string, number> = {};
    for (const n of graph.nodes) c[n.type || "Other"] = (c[n.type || "Other"] || 0) + 1;
    return c;
  }, [graph]);

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs">Knowledge Graph</div>
          <h1 className="text-3xl font-bold mt-1">The Industrial Brain, visualized.</h1>
          <p className="text-slate-400 mt-1 text-sm">Assets · Incidents · SOPs · Regulations · Documents · People — all linked.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {Object.entries(counts).map(([k, v]) => (
            <span key={k} className="pill-slate">{k}: {v}</span>
          ))}
        </div>
      </header>

      <div className="card">
        <div className="flex flex-wrap items-center gap-3">
          <input
            className="input flex-1 min-w-[200px]"
            placeholder="Search node id or label…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <div className="flex gap-1 flex-wrap">
            {TYPE_FILTERS.map((t) => (
              <button
                key={t}
                onClick={() => setFilter(t)}
                className={`pill ${filter === t ? "pill-cyan" : "pill-slate"} cursor-pointer`}
              >
                {t}
              </button>
            ))}
          </div>
          <input
            className="input w-48"
            placeholder="Focus on node id (e.g. P101)"
            value={focus || ""}
            onChange={(e) => setFocus(e.target.value || null)}
          />
          {focus && <button className="btn-ghost" onClick={() => setFocus(null)}>Reset</button>}
        </div>
      </div>

      <div className="card p-0 overflow-hidden">
        <GraphCanvas nodes={filtered.nodes} edges={filtered.edges} height={620} onNodeClick={(id) => setFocus(id)} />
      </div>
    </div>
  );
}
