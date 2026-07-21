import { useEffect, useMemo, useState } from "react";
import { ResponsiveContainer, AreaChart, Area, CartesianGrid, XAxis, YAxis, Tooltip } from "recharts";
import { api } from "../lib/api";
import { healthColor, riskColor } from "../lib/utils";

export default function MaintenanceCenter() {
  const [fleet, setFleet] = useState<any[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [report, setReport] = useState<any>(null);

  useEffect(() => {
    api.maintenance.fleet().then((rows) => {
      setFleet(rows);
      if (rows.length && !selected) setSelected(rows[0].tag);
    });
  }, []);

  useEffect(() => {
    if (!selected) return;
    api.maintenance.asset(selected).then(setReport).catch(() => setReport(null));
  }, [selected]);

  const gaugeAngle = useMemo(() => (report ? Math.min(180, (report.failure_risk || 0) * 180) : 0), [report]);

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Predictive Maintenance</div>
        <h1 className="text-3xl font-bold mt-1">Maintenance Center</h1>
        <p className="text-slate-400 mt-1 text-sm">Health scores, failure-risk gauges, RUL, and prescriptive recommendations per asset.</p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-1">
          <div className="h-section mb-3">Fleet Ranking</div>
          <div className="space-y-1 max-h-[60vh] overflow-y-auto pr-2">
            {fleet.map((a) => (
              <button
                key={a.tag}
                onClick={() => setSelected(a.tag)}
                className={`w-full text-left p-3 rounded-xl transition border ${selected === a.tag ? "bg-cyan-400/10 border-cyan-400/30" : "border-white/5 hover:bg-white/5"}`}
              >
                <div className="flex items-center justify-between">
                  <div className="font-semibold text-slate-100">{a.tag}</div>
                  <span className={riskColor(a.risk_level)}>{a.risk_level}</span>
                </div>
                <div className="text-xs text-slate-400 mt-1">{a.name}</div>
                <div className="mt-2 flex items-center justify-between text-[11px]">
                  <span className={healthColor(a.health_score)}>Health {a.health_score.toFixed(0)}</span>
                  <span className="text-slate-400">Risk {Math.round(a.failure_risk * 100)}%</span>
                  <span className="text-slate-400">RUL {a.rul_days}d</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {report && (
            <>
              <div className="card">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="label-xs">Selected Asset</div>
                    <div className="text-2xl font-bold mt-1">{report.asset.tag} — {report.asset.name}</div>
                    <div className="text-sm text-slate-400 mt-1">{report.asset.type} · {report.asset.location} · {report.asset.criticality} criticality</div>
                  </div>
                  <span className={riskColor(report.risk_level) + " text-sm"}>{report.risk_level} Risk</span>
                </div>
                <div className="mt-5 grid grid-cols-3 gap-3">
                  <Metric label="Health Score" value={`${report.health_score.toFixed(0)}/100`} tone="cyan" />
                  <Metric label="Failure Risk" value={`${Math.round(report.failure_risk * 100)}%`} tone="amber" />
                  <Metric label="RUL" value={`${report.rul_days}d`} tone="violet" />
                </div>
                <div className="mt-5">
                  <div className="label-xs mb-2">Failure-risk gauge</div>
                  <div className="h-6 rounded-full bg-white/5 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-400 via-amber-400 to-rose-500"
                      style={{ width: `${gaugeAngle * (100 / 180)}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="card">
                <div className="h-section mb-3">12-month Health Trend</div>
                <div className="h-64">
                  <ResponsiveContainer>
                    <AreaChart data={report.health_trend}>
                      <defs>
                        <linearGradient id="h" x1="0" x2="0" y1="0" y2="1">
                          <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.5} />
                          <stop offset="100%" stopColor="#22d3ee" stopOpacity={0.0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 6" stroke="#1a2238" />
                      <XAxis dataKey="month" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 100]} />
                      <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
                      <Area type="monotone" dataKey="health" stroke="#22d3ee" fill="url(#h)" strokeWidth={2.5} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="card">
                  <div className="h-section mb-3">Recommendations</div>
                  <ul className="space-y-2 text-sm">
                    {report.recommendations.map((r: string, i: number) => (
                      <li key={i} className="flex gap-2"><span className="text-cyan-300">▸</span><span className="text-slate-200">{r}</span></li>
                    ))}
                  </ul>
                </div>
                <div className="card">
                  <div className="h-section mb-3">Recent Incidents</div>
                  <ul className="space-y-2 text-sm">
                    {report.recent_incidents.length === 0 && <li className="text-slate-400">None.</li>}
                    {report.recent_incidents.map((i: any) => (
                      <li key={i.id} className="flex justify-between gap-2">
                        <span className="text-slate-200">{i.id} — {i.title}</span>
                        <span className={riskColor(i.severity)}>{i.severity}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="card">
                <div className="h-section mb-3">Open Work Orders</div>
                {report.open_work_orders.length === 0 && <div className="text-slate-400 text-sm">No open work orders.</div>}
                <ul className="space-y-2 text-sm">
                  {report.open_work_orders.map((w: any) => (
                    <li key={w.id} className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-slate-200">{w.id} — {w.description}</span>
                      <span className="flex gap-2"><span className="pill-violet">{w.priority}</span></span>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone: "cyan" | "amber" | "violet" }) {
  const tones: Record<string, string> = {
    cyan: "from-cyan-400/20", amber: "from-amber-400/20", violet: "from-violet-400/20",
  };
  return (
    <div className={`rounded-xl p-4 bg-gradient-to-b ${tones[tone]} to-transparent border border-white/5`}>
      <div className="label-xs">{label}</div>
      <div className="text-2xl font-extrabold mt-1">{value}</div>
    </div>
  );
}
