import { useEffect, useState } from "react";
import { ResponsiveContainer, RadialBarChart, RadialBar, Legend, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import KpiCard from "../components/KpiCard";
import { Crown, Activity, ShieldCheck, AlertTriangle, FileText } from "lucide-react";
import { api } from "../lib/api";

export default function ExecutiveDashboard() {
  const [kpi, setKpi] = useState<any>(null);
  const [fleet, setFleet] = useState<any[]>([]);
  const [compliance, setCompliance] = useState<any[]>([]);

  useEffect(() => {
    api.dashboard().then(setKpi);
    api.maintenance.fleet().then(setFleet);
    api.compliance.all().then(setCompliance);
  }, []);

  if (!kpi) return <div className="text-slate-400">Loading executive view…</div>;

  const compRadial = compliance.map((c, i) => ({
    name: c.body, value: c.overall_score, fill: ["#22d3ee", "#8b5cf6", "#f59e0b"][i % 3],
  }));

  return (
    <div className="space-y-5">
      <header className="flex items-center gap-3">
        <Crown className="w-6 h-6 text-amber-300" />
        <div>
          <div className="label-xs">Executive View</div>
          <h1 className="text-3xl font-bold mt-1">OMEGA REFINERY — Board snapshot</h1>
        </div>
      </header>

      <section className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard label="Plant Health" value={`${kpi.avg_asset_health}/100`} icon={<Activity className="w-5 h-5" />} accent="green" />
        <KpiCard label="Compliance" value={`${kpi.compliance_score}/100`} icon={<ShieldCheck className="w-5 h-5" />} accent="violet" />
        <KpiCard label="High-Risk Assets" value={kpi.high_risk_assets} icon={<AlertTriangle className="w-5 h-5" />} accent="amber" />
        <KpiCard label="Knowledge Graph" value={`${kpi.knowledge_graph_nodes}`} hint="nodes connected" icon={<Crown className="w-5 h-5" />} accent="cyan" />
        <KpiCard label="Documents" value={kpi.documents_processed} icon={<FileText className="w-5 h-5" />} accent="cyan" />
      </section>

      <section className="grid lg:grid-cols-2 gap-4">
        <div className="card">
          <div className="h-section mb-3">Compliance by body</div>
          <div className="h-72">
            <ResponsiveContainer>
              <RadialBarChart innerRadius="30%" outerRadius="100%" data={compRadial} startAngle={210} endAngle={-30}>
                <RadialBar dataKey="value" cornerRadius={6} background={{ fill: "rgba(255,255,255,0.04)" }} />
                <Legend iconSize={10} wrapperStyle={{ color: "#cbd5e1", fontSize: 12 }} />
                <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
              </RadialBarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <div className="h-section mb-3">Failure-risk leaderboard</div>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={fleet.slice(0, 8).map((a) => ({ tag: a.tag, risk: Math.round(a.failure_risk * 100) }))} layout="vertical">
                <CartesianGrid strokeDasharray="3 6" stroke="#1a2238" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="tag" stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
                <Bar dataKey="risk" fill="#ef4444" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="card">
        <div className="h-section mb-3">Strategic narrative</div>
        <ul className="space-y-2 text-sm text-slate-200">
          <li>▸ INC-2024-018 (P101) traced to an unescalated 2023 vibration alert — institutionalized as a CAPA across the P-class fleet.</li>
          <li>▸ OISD-178 audit posture at {compliance.find((c) => c.body.includes("OISD"))?.overall_score ?? "—"}/100; closing top 2 gaps lifts overall by ~12 points.</li>
          <li>▸ Predicted-failure horizon: {kpi.predicted_failures_30d} assets need attention in next 30 days.</li>
          <li>▸ Knowledge graph has {kpi.knowledge_graph_nodes} nodes / {kpi.knowledge_graph_edges} edges — every audit finding is now traceable to a node.</li>
        </ul>
      </section>
    </div>
  );
}
