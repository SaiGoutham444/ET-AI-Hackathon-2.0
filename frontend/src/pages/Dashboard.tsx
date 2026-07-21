import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, X } from "lucide-react";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar, Legend, PieChart, Pie, Cell,
} from "recharts";
import { FileText, ShieldCheck, Activity, AlertTriangle, Brain, Share2, Wrench, Clock } from "lucide-react";
import KpiCard from "../components/KpiCard";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useIndustryConfig, useTerm } from "../lib/industry";

const PIE_COLORS = ["#22d3ee", "#8b5cf6", "#f59e0b", "#10b981", "#ef4444"];

export default function Dashboard() {
  const [kpi, setKpi] = useState<any>(null);
  const [fleet, setFleet] = useState<any[]>([]);
  const [compliance, setCompliance] = useState<any[]>([]);
  const auth = useAuth();
  const { config } = useIndustryConfig();
  const assetTerm = useTerm("Asset");
  const orgName = auth.org?.name || "OMEGA REFINERY";
  const industryName = config?.industry_name;
  const nav = useNavigate();
  const dismissKey = useMemo(
    () => `kognos.onboarding.dismissed.${auth.org?.uuid ?? "anon"}`,
    [auth.org?.uuid],
  );
  const [showOnboarding, setShowOnboarding] = useState<boolean>(() => {
    try { return !sessionStorage.getItem(dismissKey); } catch { return true; }
  });
  useEffect(() => {
    try { setShowOnboarding(!sessionStorage.getItem(dismissKey)); } catch { /* noop */ }
  }, [dismissKey]);
  const demoQueries = config?.demo_queries ?? [];

  useEffect(() => {
    api.dashboard().then(setKpi).catch(() => {});
    api.maintenance.fleet().then(setFleet).catch(() => {});
    api.compliance.all().then(setCompliance).catch(() => {});
  }, []);

  if (!kpi) return <div className="text-slate-400">Loading plant intelligence…</div>;

  const riskBuckets = ["Critical", "High", "Medium", "Low"].map((r) => ({
    name: r,
    value: fleet.filter((a) => a.risk_level === r).length,
  }));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs" style={{ color: "var(--industry-primary)" }}>
            {industryName ? `${industryName} · Operations Console` : "Operations Console"}
          </div>
          <h1 className="text-3xl font-bold mt-1">{orgName} — Plant Intelligence</h1>
          <p className="text-slate-400 mt-1">
            Real-time KPIs across documents, {assetTerm.toLowerCase()}s, incidents, and compliance.
          </p>
        </div>
        <div className="text-xs text-slate-400">Updated just now</div>
      </header>

      {showOnboarding && auth.accessToken && demoQueries.length > 0 && (
        <div
          className="rounded-2xl p-4 relative"
          style={{
            backgroundImage:
              "linear-gradient(90deg, var(--industry-primary-soft, rgba(14,165,233,0.14)), var(--industry-accent-soft, rgba(139,92,246,0.14)))",
            boxShadow: "inset 0 0 0 1px var(--industry-primary-soft, rgba(14,165,233,0.28))",
          }}
        >
          <button
            onClick={() => {
              try { sessionStorage.setItem(dismissKey, "1"); } catch { /* noop */ }
              setShowOnboarding(false);
            }}
            className="absolute top-3 right-3 text-slate-400 hover:text-slate-100"
            aria-label="Dismiss onboarding"
          >
            <X className="w-4 h-4" />
          </button>
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Sparkles className="w-4 h-4" style={{ color: "var(--industry-primary)" }} />
            Welcome to {orgName}. Your {industryName ?? "plant"} is seeded and ready.
          </div>
          <div className="text-xs text-slate-300 mt-1">
            Try one of these queries — every answer includes sources, graph evidence, and confidence.
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {demoQueries.slice(0, 6).map((q) => (
              <button
                key={q}
                onClick={() => nav(`/plantgpt?q=${encodeURIComponent(q)}`)}
                className="px-3 py-1.5 rounded-full text-xs bg-white/5 hover:bg-white/10 border border-white/10 text-slate-200"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Documents Processed" value={kpi.documents_processed} icon={<FileText className="w-5 h-5" />} accent="cyan" />
        <KpiCard label="Avg Compliance Score" value={`${kpi.compliance_score}/100`} icon={<ShieldCheck className="w-5 h-5" />} accent="violet" />
        <KpiCard label="Avg Asset Health" value={`${kpi.avg_asset_health}/100`} icon={<Activity className="w-5 h-5" />} accent="green" />
        <KpiCard label="High-Risk Assets" value={kpi.high_risk_assets} hint="failure_risk ≥ 0.35" icon={<AlertTriangle className="w-5 h-5" />} accent="amber" />
        <KpiCard label="Predicted Failures (30d)" value={kpi.predicted_failures_30d} icon={<Wrench className="w-5 h-5" />} accent="red" />
        <KpiCard label="Knowledge Graph" value={`${kpi.knowledge_graph_nodes} / ${kpi.knowledge_graph_edges}`} hint="nodes / edges" icon={<Share2 className="w-5 h-5" />} accent="cyan" />
        <KpiCard label="Open Incidents" value={kpi.open_incidents} icon={<AlertTriangle className="w-5 h-5" />} accent="amber" />
        <KpiCard label="Maintenance Backlog" value={kpi.maintenance_backlog} icon={<Clock className="w-5 h-5" />} accent="violet" />
      </section>

      <section className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div className="h-section">Incident Trend (12 mo)</div>
            <span className="pill-cyan">Live</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer>
              <LineChart data={kpi.incident_trend}>
                <CartesianGrid strokeDasharray="3 6" stroke="#1a2238" />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
                <Line type="monotone" dataKey="incidents" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 3, fill: "#22d3ee" }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="h-section mb-3">Asset Risk Distribution</div>
          <div className="h-72">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={riskBuckets} dataKey="value" nameKey="name" innerRadius={50} outerRadius={90} paddingAngle={3}>
                  {riskBuckets.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Legend wrapperStyle={{ fontSize: 12, color: "#cbd5e1" }} />
                <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div className="h-section">Top Failure-Risk Assets</div>
            <span className="pill-amber">Ranked</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={fleet.slice(0, 6).map((a) => ({ tag: a.tag, risk: Math.round(a.failure_risk * 100), health: a.health_score }))}>
                <CartesianGrid strokeDasharray="3 6" stroke="#1a2238" />
                <XAxis dataKey="tag" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ background: "#0f1626", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10 }} />
                <Legend wrapperStyle={{ fontSize: 12, color: "#cbd5e1" }} />
                <Bar dataKey="risk" name="Failure risk %" fill="#ef4444" radius={[6, 6, 0, 0]} />
                <Bar dataKey="health" name="Health score" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="h-section mb-3">Compliance Snapshot</div>
          <div className="space-y-3">
            {compliance.map((c) => (
              <div key={c.body}>
                <div className="flex items-center justify-between text-sm">
                  <div className="font-medium text-slate-200">{c.body}</div>
                  <div className="text-slate-400">{c.overall_score}/100</div>
                </div>
                <div className="mt-1 h-2 rounded-full bg-white/5 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-cyan-400 to-violet-500"
                    style={{ width: `${c.overall_score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="grid lg:grid-cols-2 gap-4">
        <div className="card">
          <div className="flex items-center gap-3 mb-3">
            <Brain className="w-5 h-5 text-cyan-300" />
            <div className="h-section">Quick Ask</div>
          </div>
          <p className="text-sm text-slate-400">Jump into PlantGPT and ask the system anything about {orgName}.</p>
          <a href="/plantgpt" className="btn-primary mt-3 inline-flex">Open PlantGPT →</a>
        </div>
        <div className="card">
          <div className="flex items-center gap-3 mb-3">
            <Share2 className="w-5 h-5 text-violet-300" />
            <div className="h-section">Knowledge Graph</div>
          </div>
          <p className="text-sm text-slate-400">Explore the live graph of assets, incidents, SOPs, and regulations.</p>
          <a href="/graph" className="btn-ghost mt-3 inline-flex">Open Graph →</a>
        </div>
      </section>
    </div>
  );
}
