import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { api } from "../lib/api";
import { fmtDate, healthColor, riskColor } from "../lib/utils";

const TYPE_ICON: Record<string, string> = {
  Pump: "P", Vessel: "V", HeatExchanger: "HX", Compressor: "C", Tank: "T", Reactor: "R",
};

export default function DigitalTwin() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [detail, setDetail] = useState<any>(null);

  useEffect(() => {
    api.twin.layout().then((d) => setAssets(d.assets || []));
  }, []);

  useEffect(() => {
    if (!selected) { setDetail(null); return; }
    api.twin.asset(selected).then(setDetail).catch(() => setDetail(null));
  }, [selected]);

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Digital Twin</div>
        <h1 className="text-3xl font-bold mt-1">Plant Layout — interactive.</h1>
        <p className="text-slate-400 mt-1 text-sm">Click any asset to inspect history, incidents, work orders, SOPs, and graph relationships.</p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-2 p-0 overflow-hidden">
          <div className="relative h-[620px] bg-[radial-gradient(circle_at_30%_30%,rgba(34,211,238,0.06),transparent_60%),radial-gradient(circle_at_70%_70%,rgba(139,92,246,0.05),transparent_60%)] border border-white/5 rounded-2xl">
            <div className="absolute top-3 left-3 text-xs text-slate-400">OMEGA REFINERY — top view</div>
            <svg className="absolute inset-0 w-full h-full pointer-events-none">
              <defs>
                <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                  <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
                </pattern>
              </defs>
              <rect width="100%" height="100%" fill="url(#grid)" />
            </svg>
            {assets.map((a) => (
              <motion.button
                key={a.tag}
                whileHover={{ scale: 1.06 }}
                onClick={() => setSelected(a.tag)}
                className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-2xl px-3 py-2 border text-xs font-bold transition-all shadow-glow ${
                  selected === a.tag ? "border-cyan-400 bg-cyan-400/15 text-cyan-100" : "border-white/10 bg-ink-800/80 text-slate-100 hover:border-cyan-400/40"
                }`}
                style={{ left: a.x, top: a.y }}
              >
                <div className="flex items-center gap-2">
                  <span className="h-6 w-6 rounded-md bg-gradient-to-br from-cyan-400 to-violet-500 text-ink-950 grid place-items-center text-[10px]">{TYPE_ICON[a.type] || "?"}</span>
                  <div>
                    <div>{a.tag}</div>
                    <div className={"text-[10px] " + healthColor(a.health_score)}>H{a.health_score.toFixed(0)}</div>
                  </div>
                </div>
              </motion.button>
            ))}
          </div>
        </div>

        <div className="card">
          {!detail && (
            <div className="text-slate-400 text-sm">Select an asset on the map to see its full record.</div>
          )}
          {detail && (
            <div className="space-y-4">
              <div>
                <div className="label-xs">Asset</div>
                <div className="text-2xl font-bold">{detail.asset.tag} — {detail.asset.name}</div>
                <div className="text-sm text-slate-400 mt-1">{detail.asset.type} · {detail.asset.location}</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  <span className="pill-cyan">Health {detail.asset.health_score.toFixed(0)}</span>
                  <span className={riskColor(detail.asset.failure_risk)}>Risk {Math.round(detail.asset.failure_risk * 100)}%</span>
                  <span className="pill-slate">RUL {detail.asset.rul_days}d</span>
                  <span className="pill-violet">{detail.asset.criticality}</span>
                </div>
              </div>
              <div>
                <div className="label-xs">Incidents ({detail.incidents.length})</div>
                <ul className="mt-2 space-y-2 text-sm">
                  {detail.incidents.slice(0, 4).map((i: any) => (
                    <li key={i.id} className="p-2 rounded-lg bg-ink-700/40 border border-white/5">
                      <div className="flex justify-between"><span className="font-medium text-slate-200">{i.id}</span><span className={riskColor(i.severity)}>{i.severity}</span></div>
                      <div className="text-slate-300 text-xs mt-1">{i.title}</div>
                    </li>
                  ))}
                  {!detail.incidents.length && <li className="text-slate-400">No incidents on record.</li>}
                </ul>
              </div>
              <div>
                <div className="label-xs">Work Orders ({detail.work_orders.length})</div>
                <ul className="mt-2 space-y-1 text-sm">
                  {detail.work_orders.slice(0, 4).map((w: any) => (
                    <li key={w.id} className="flex justify-between"><span>{w.id} — {w.description}</span><span className={w.status === "Open" ? "pill-amber" : "pill-green"}>{w.status}</span></li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="label-xs">SOPs</div>
                <ul className="mt-2 space-y-1 text-sm">
                  {detail.sops.map((s: any) => <li key={s.id} className="text-slate-300">▸ {s.id} — {s.title}</li>)}
                </ul>
              </div>
              <div>
                <div className="label-xs">Timeline ({detail.timeline.length})</div>
                <ol className="mt-2 border-l border-white/10 ml-3 space-y-3">
                  {detail.timeline.map((e: any, i: number) => (
                    <li key={i} className="pl-4 relative">
                      <span className="absolute -left-1.5 mt-1 h-2.5 w-2.5 rounded-full bg-cyan-400" />
                      <div className="text-[11px] text-slate-400">{fmtDate(e.date)}</div>
                      <div className="text-sm text-slate-200">{e.title}</div>
                    </li>
                  ))}
                </ol>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
