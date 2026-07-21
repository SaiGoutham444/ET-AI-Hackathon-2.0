import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Play } from "lucide-react";
import { api } from "../lib/api";
import { fmtDate, riskColor } from "../lib/utils";

export default function IncidentAnalyzer() {
  const [incidents, setIncidents] = useState<any[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [rca, setRca] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.incidents.list().then((rows) => {
      setIncidents(rows);
      if (rows.length && !selected) setSelected(rows[0].incident_id);
    });
  }, []);

  async function runRCA(id?: string) {
    setBusy(true);
    setRca(null);
    try {
      const res = await api.incidents.rca({ incident_id: id ?? selected });
      setRca(res);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">AI Incident Analyzer</div>
        <h1 className="text-3xl font-bold mt-1">5-Why · Fishbone · CAPA — generated.</h1>
        <p className="text-slate-400 mt-1 text-sm">Pick an incident, run the RCA agent, get a full investigation report in seconds.</p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-1">
          <div className="h-section mb-3">Incidents</div>
          <div className="space-y-1 max-h-[70vh] overflow-y-auto pr-2">
            {incidents.map((i) => (
              <button
                key={i.incident_id}
                onClick={() => setSelected(i.incident_id)}
                className={`w-full text-left p-3 rounded-xl border transition ${selected === i.incident_id ? "bg-rose-400/10 border-rose-400/30" : "border-white/5 hover:bg-white/5"}`}
              >
                <div className="flex justify-between gap-2">
                  <div className="font-semibold text-slate-100">{i.incident_id}</div>
                  <span className={riskColor(i.severity)}>{i.severity}</span>
                </div>
                <div className="text-sm text-slate-300 mt-1">{i.title}</div>
                <div className="text-[11px] text-slate-400 mt-1">{i.asset_tag} · {fmtDate(i.occurred_at)}</div>
              </button>
            ))}
          </div>
          <button className="btn-primary mt-3 w-full" onClick={() => runRCA()} disabled={busy || !selected}>
            <Play className="w-4 h-4" /> Run RCA on {selected || "—"}
          </button>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {busy && <div className="card text-cyan-300">Investigating… stitching timeline, deriving root cause, drafting CAPA.</div>}
          {rca && (
            <>
              <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="card">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="label-xs">Root Cause</div>
                    <h2 className="text-xl font-bold mt-1">{rca.title}</h2>
                    <div className="text-sm text-slate-400 mt-1">Asset: {rca.asset_tag}</div>
                  </div>
                  <span className="pill-cyan">Confidence {Math.round(rca.confidence * 100)}%</span>
                </div>
                <p className="mt-3 text-slate-200">{rca.root_cause}</p>
              </motion.div>

              <div className="card">
                <div className="h-section mb-3">Timeline</div>
                <ol className="relative border-l border-white/10 ml-3 space-y-4">
                  {rca.timeline.map((e: any, i: number) => (
                    <li key={i} className="pl-4">
                      <div className="absolute -left-1.5 mt-1 h-3 w-3 rounded-full bg-cyan-400 ring-4 ring-cyan-400/20" />
                      <div className="text-xs text-slate-400">{e.date}</div>
                      <div className="font-semibold text-slate-100">{e.title}</div>
                      <div className="text-sm text-slate-300">{e.details}</div>
                      <span className={"mt-1 " + riskColor(e.severity)}>{e.severity}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="card">
                  <div className="h-section mb-3">5-Why</div>
                  <ol className="space-y-2 text-sm list-decimal list-inside text-slate-200">
                    {rca.five_whys.map((w: string, i: number) => <li key={i}>{w}</li>)}
                  </ol>
                </div>
                <div className="card">
                  <div className="h-section mb-3">Fishbone</div>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    {Object.entries(rca.fishbone).map(([cat, items]) => (
                      <div key={cat} className="p-3 rounded-xl bg-ink-700/40 border border-white/5">
                        <div className="font-semibold text-cyan-300">{cat}</div>
                        <ul className="mt-1 space-y-1 text-slate-300">
                          {(items as string[]).map((x, j) => <li key={j}>• {x}</li>)}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="card">
                  <div className="h-section mb-3">CAPA</div>
                  <ul className="space-y-2 text-sm">
                    {rca.capa.map((c: string, i: number) => <li key={i} className="flex gap-2"><span className="text-violet-300">●</span><span>{c}</span></li>)}
                  </ul>
                </div>
                <div className="card">
                  <div className="h-section mb-3">Recommendations</div>
                  <ul className="space-y-2 text-sm">
                    {rca.recommendations.map((c: string, i: number) => <li key={i} className="flex gap-2"><span className="text-emerald-300">▸</span><span>{c}</span></li>)}
                  </ul>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
