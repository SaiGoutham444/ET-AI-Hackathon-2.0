import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmtDate, riskColor } from "../lib/utils";

const TYPE_COLORS: Record<string, string> = {
  Install: "pill-cyan", Maintenance: "pill-violet", Incident: "pill-red", Inspection: "pill-amber", Audit: "pill-amber", Repair: "pill-green",
};

export default function TimelineExplorer() {
  const [assets, setAssets] = useState<any[]>([]);
  const [tag, setTag] = useState<string | null>(null);
  const [events, setEvents] = useState<any[]>([]);

  useEffect(() => {
    api.assets.list().then((rows) => {
      setAssets(rows);
      if (rows.length) setTag(rows.find((a: any) => a.tag === "P101")?.tag || rows[0].tag);
    });
  }, []);

  useEffect(() => {
    if (!tag) return;
    api.timeline.byAsset(tag).then(setEvents).catch(() => setEvents([]));
  }, [tag]);

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Timeline Explorer</div>
        <h1 className="text-3xl font-bold mt-1">Asset history — visualized.</h1>
        <p className="text-slate-400 mt-1 text-sm">From installation to incidents to audits, the entire life of an asset on one ribbon.</p>
      </header>

      <div className="card flex flex-wrap items-center gap-2">
        <span className="label-xs">Asset</span>
        <select value={tag || ""} onChange={(e) => setTag(e.target.value)} className="input w-64">
          {assets.map((a) => <option key={a.tag} value={a.tag}>{a.tag} — {a.name}</option>)}
        </select>
      </div>

      <div className="card">
        {!events.length ? <div className="text-slate-400">No events.</div> : (
          <div className="relative">
            <div className="absolute left-0 right-0 top-1/2 h-px bg-gradient-to-r from-cyan-400/0 via-cyan-400/40 to-cyan-400/0" />
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {events.map((e, i) => (
                <div key={i} className="relative p-4 rounded-xl bg-ink-700/40 border border-white/5">
                  <div className="flex items-center justify-between">
                    <span className={TYPE_COLORS[e.event_type] || "pill-slate"}>{e.event_type}</span>
                    <span className={riskColor(e.severity)}>{e.severity}</span>
                  </div>
                  <div className="mt-2 text-xs text-slate-400">{fmtDate(e.event_date)}</div>
                  <div className="font-semibold text-slate-100 mt-1">{e.title}</div>
                  <div className="text-sm text-slate-300 mt-1">{e.details}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
