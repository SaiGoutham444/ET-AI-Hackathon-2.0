import { useEffect, useState } from "react";
import { Zap } from "lucide-react";
import { api } from "../lib/api";
import { riskColor } from "../lib/utils";

export default function FailureSimulator() {
  const [assets, setAssets] = useState<any[]>([]);
  const [tag, setTag] = useState<string>("P101");
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.assets.list().then(setAssets);
  }, []);

  async function run() {
    setBusy(true);
    try {
      const r = await api.simulator.run(tag);
      setResult(r);
    } catch (e: any) {
      alert(e.message || e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Failure Impact Simulator</div>
        <h1 className="text-3xl font-bold mt-1">What happens if it fails tomorrow?</h1>
        <p className="text-slate-400 mt-1 text-sm">Graph-driven cascade analysis: affected assets, downtime, production loss, and recommended actions.</p>
      </header>

      <div className="card flex flex-wrap items-center gap-3">
        <span className="label-xs">Simulate failure of</span>
        <select value={tag} onChange={(e) => setTag(e.target.value)} className="input w-64">
          {assets.map((a) => <option key={a.tag} value={a.tag}>{a.tag} — {a.name}</option>)}
        </select>
        <button className="btn-primary" onClick={run} disabled={busy}><Zap className="w-4 h-4" />Run Simulation</button>
      </div>

      {result && (
        <>
          <div className="grid lg:grid-cols-3 gap-4">
            <div className="card">
              <div className="label-xs">Risk Level</div>
              <div className={"mt-2 text-2xl font-extrabold " + (result.risk_level === "Critical" ? "text-rose-300" : result.risk_level === "High" ? "text-amber-300" : "text-violet-300")}>{result.risk_level}</div>
            </div>
            <div className="card">
              <div className="label-xs">Estimated Downtime</div>
              <div className="mt-2 text-2xl font-extrabold">{result.estimated_downtime_hours} h</div>
            </div>
            <div className="card">
              <div className="label-xs">Production Loss</div>
              <div className="mt-2 text-2xl font-extrabold">${result.production_loss_usd.toLocaleString()}</div>
            </div>
          </div>

          <div className="card">
            <div className="h-section mb-2">Cascade Summary</div>
            <p className="text-slate-200 text-sm">{result.cascade_summary}</p>
          </div>

          <div className="card">
            <div className="h-section mb-3">Affected Assets / Records</div>
            {!result.affected_assets.length && <div className="text-slate-400 text-sm">No downstream nodes found in graph.</div>}
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-slate-400 text-left">
                  <tr>
                    <th className="py-2 pr-4">Node</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Via</th>
                    <th className="py-2 pr-4">Relation</th>
                    <th className="py-2 pr-4">Depth</th>
                  </tr>
                </thead>
                <tbody>
                  {result.affected_assets.map((a: any, i: number) => (
                    <tr key={i} className="border-t border-white/5">
                      <td className="py-2 pr-4 font-medium text-slate-100">{a.tag}</td>
                      <td className="py-2 pr-4"><span className="pill-violet">{a.type}</span></td>
                      <td className="py-2 pr-4 text-slate-300">{a.via}</td>
                      <td className="py-2 pr-4 text-slate-300">{a.relation || "—"}</td>
                      <td className="py-2 pr-4 text-slate-400">{a.depth}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <div className="h-section mb-3">Recommended Actions</div>
            <ol className="space-y-2 text-sm list-decimal list-inside text-slate-200">
              {result.recommended_actions.map((a: string, i: number) => <li key={i}>{a}</li>)}
            </ol>
          </div>
        </>
      )}
    </div>
  );
}
