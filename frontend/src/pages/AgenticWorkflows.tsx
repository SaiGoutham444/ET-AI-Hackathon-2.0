import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Workflow, Play, CheckCircle2, AlertTriangle, Loader2, Sparkles, FileText } from "lucide-react";
import { api } from "../lib/api";
import ConfidenceBadge from "../components/ConfidenceBadge";

type Catalog = {
  id: string;
  title: string;
  description: string;
  input: string;
  steps: string[];
};

export default function AgenticWorkflows() {
  const [catalog, setCatalog] = useState<Catalog[]>([]);
  const [incidents, setIncidents] = useState<any[]>([]);
  const [assets, setAssets] = useState<any[]>([]);
  const [bodies] = useState(["OISD", "FACTORYACT", "PESO"]);
  const [selected, setSelected] = useState<string>("incident_investigation");
  const [incidentId, setIncidentId] = useState<string>("INC-2024-018");
  const [assetTag, setAssetTag] = useState<string>("P101");
  const [bodyCode, setBodyCode] = useState<string>("OISD");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [shownSteps, setShownSteps] = useState<number>(0);

  useEffect(() => {
    api.workflows.catalog().then((r) => setCatalog(r.workflows || []));
    api.incidents.list().then(setIncidents);
    api.assets.list().then(setAssets);
  }, []);

  const wf = catalog.find((c) => c.id === selected);

  async function run() {
    setRunning(true);
    setResult(null);
    setShownSteps(0);
    try {
      let res: any;
      if (selected === "incident_investigation") res = await api.workflows.incident(incidentId);
      else if (selected === "asset_deep_dive") res = await api.workflows.asset(assetTag);
      else res = await api.workflows.compliance(bodyCode);
      setResult(res);
      // animate reveals
      for (let i = 1; i <= (res.steps?.length || 0); i++) {
        await new Promise((r) => setTimeout(r, 350));
        setShownSteps(i);
      }
    } catch (e: any) {
      setResult({ error: e.message || String(e) });
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs flex items-center gap-2"><Workflow className="w-4 h-4 text-cyan-300" /> Agentic Workflows</div>
          <h1 className="text-3xl font-bold mt-1">Autonomous multi-agent chains.</h1>
          <p className="text-slate-400 mt-1 text-sm">
            One trigger fans out to eight specialized agents. Each agent's output flows into the next.
            The whole investigation finishes in seconds with full citations.
          </p>
        </div>
        <div className="flex gap-2">
          <span className="pill-cyan">Document Intelligence</span>
          <span className="pill-violet">RCA</span>
          <span className="pill-amber">Compliance</span>
          <span className="pill-green">Synthesis</span>
        </div>
      </header>

      <div className="grid lg:grid-cols-3 gap-5">
        <div className="card lg:col-span-1">
          <div className="h-section mb-3">Workflow Catalog</div>
          <div className="space-y-2">
            {catalog.map((c) => (
              <button
                key={c.id}
                onClick={() => setSelected(c.id)}
                className={`w-full text-left p-3 rounded-xl border transition ${selected === c.id ? "bg-cyan-400/10 border-cyan-400/30" : "border-white/5 hover:bg-white/5"}`}
              >
                <div className="font-semibold text-slate-100">{c.title}</div>
                <div className="text-xs text-slate-400 mt-1">{c.description}</div>
                <div className="mt-2 flex flex-wrap gap-1">
                  {c.steps.map((s) => <span key={s} className="pill-slate text-[10px]">{s}</span>)}
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          <div className="card">
            <div className="h-section mb-3">Trigger</div>
            <div className="flex flex-wrap items-center gap-3">
              {selected === "incident_investigation" && (
                <>
                  <span className="label-xs">Incident</span>
                  <select className="input w-72" value={incidentId} onChange={(e) => setIncidentId(e.target.value)}>
                    {incidents.map((i) => <option key={i.incident_id} value={i.incident_id}>{i.incident_id} — {i.title}</option>)}
                  </select>
                </>
              )}
              {selected === "asset_deep_dive" && (
                <>
                  <span className="label-xs">Asset</span>
                  <select className="input w-72" value={assetTag} onChange={(e) => setAssetTag(e.target.value)}>
                    {assets.map((a) => <option key={a.tag} value={a.tag}>{a.tag} — {a.name}</option>)}
                  </select>
                </>
              )}
              {selected === "compliance_audit_package" && (
                <>
                  <span className="label-xs">Regulatory body</span>
                  <select className="input w-72" value={bodyCode} onChange={(e) => setBodyCode(e.target.value)}>
                    {bodies.map((b) => <option key={b} value={b}>{b}</option>)}
                  </select>
                </>
              )}
              <button className="btn-primary" onClick={run} disabled={running}>
                {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                {running ? "Running agents…" : "Run workflow"}
              </button>
              {result?.total_latency_ms != null && (
                <span className="pill-cyan">{result.total_latency_ms} ms · {result.agent_count} agents</span>
              )}
            </div>
            {wf && (
              <div className="mt-4 text-xs text-slate-400">
                Pipeline: <span className="text-slate-200">{wf.steps.join(" → ")}</span>
              </div>
            )}
          </div>

          {result?.error && (
            <div className="card text-rose-300">Workflow error: {result.error}</div>
          )}

          {result?.steps && (
            <div className="space-y-3">
              {result.steps.map((s: any, i: number) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: i < shownSteps ? 1 : 0.25, y: 0 }}
                  className="card"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-cyan-400/20 to-violet-500/20 grid place-items-center text-cyan-200 font-bold text-sm">
                        {i + 1}
                      </div>
                      <div>
                        <div className="font-semibold text-slate-100">{s.agent}</div>
                        <div className="text-xs text-slate-400">{s.output?.summary || s.error}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {s.status === "ok" ? <CheckCircle2 className="w-4 h-4 text-emerald-300" /> : <AlertTriangle className="w-4 h-4 text-rose-300" />}
                      <span className="pill-slate">{s.latency_ms} ms</span>
                    </div>
                  </div>

                  {/* Per-agent rich output */}
                  {s.output && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-slate-400 hover:text-cyan-300">Show agent output</summary>
                      <div className="mt-2 grid md:grid-cols-2 gap-2">
                        {Object.entries(s.output).filter(([k]) => !["full", "summary", "subgraph"].includes(k)).map(([k, v]) => (
                          <div key={k} className="p-2 rounded-lg bg-ink-700/40 border border-white/5">
                            <div className="text-[10px] uppercase tracking-wider text-slate-400">{k}</div>
                            <div className="text-slate-200 break-words text-xs mt-0.5">
                              {typeof v === "object" ? JSON.stringify(v).slice(0, 360) : String(v)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </details>
                  )}

                  {/* Highlight the final synthesis bubble */}
                  {s.agent === "PlantGPT Synthesis" && s.output?.answer && (
                    <div className="mt-4 rounded-xl bg-gradient-to-br from-cyan-400/5 to-violet-500/5 border border-cyan-400/20 p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Sparkles className="w-4 h-4 text-cyan-300" />
                        <div className="font-semibold text-slate-100">Executive synthesis</div>
                        <ConfidenceBadge value={s.output.confidence} />
                      </div>
                      <div className="text-sm text-slate-200 whitespace-pre-wrap leading-relaxed">{s.output.answer}</div>
                      {s.output.sources?.length > 0 && (
                        <div className="mt-3 flex flex-wrap items-center gap-2">
                          <FileText className="w-3.5 h-3.5 text-slate-400" />
                          {s.output.sources.map((src: string) => <span key={src} className="pill-slate">{src}</span>)}
                        </div>
                      )}
                    </div>
                  )}
                </motion.div>
              ))}
            </div>
          )}

          {!result && !running && (
            <div className="card text-slate-400 text-sm">
              Pick a workflow and trigger to see the agents fire in sequence.
              Each step shows its own latency, output summary, and expandable detail.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
