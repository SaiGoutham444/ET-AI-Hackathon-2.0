import { useEffect, useState } from "react";
import { ShieldCheck, AlertTriangle, FileSignature, Download, FileDown } from "lucide-react";
import { api } from "../lib/api";
import CARModal from "../components/CARModal";

export default function ComplianceCenter() {
  const [reports, setReports] = useState<any[]>([]);
  const [openCAR, setOpenCAR] = useState<string | null>(null);

  useEffect(() => { api.compliance.all().then(setReports); }, []);

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs">Compliance Intelligence</div>
          <h1 className="text-3xl font-bold mt-1">Compliance Center</h1>
          <p className="text-slate-400 mt-1 text-sm">OISD · Factory Act · PESO scoring with gap narratives and AI-generated Corrective Action Records.</p>
        </div>
        <div className="flex flex-wrap gap-2 items-center">
          <span className="pill-cyan">Per-body scoring</span>
          <span className="pill-amber">Gap narratives</span>
          <span className="pill-green">CAR generator</span>
          <button
            onClick={() => api.exports.downloadCsv("compliance").catch(alert)}
            className="btn-ghost text-xs"
            title="Download all compliance items as CSV"
          >
            <Download className="w-3.5 h-3.5 mr-1" /> Export CSV
          </button>
        </div>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        {reports.map((r) => (
          <div key={r.body} className="card">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-cyan-300" />
                <div className="font-semibold text-slate-100">{r.body}</div>
              </div>
              <div className="text-2xl font-extrabold">{r.overall_score}<span className="text-base text-slate-400">/100</span></div>
            </div>
            <div className="mt-3 h-2 rounded-full bg-white/5 overflow-hidden">
              <div className="h-full bg-gradient-to-r from-cyan-400 to-violet-500" style={{ width: `${r.overall_score}%` }} />
            </div>
            <div className="label-xs mt-4">Items</div>
            <ul className="mt-2 space-y-2 text-sm">
              {r.items.map((it: any) => (
                <li key={it.code} className="flex items-center justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <div className="text-slate-200 truncate">{it.code} — {it.title}</div>
                    <div className="mt-1 flex flex-wrap gap-3">
                      <button
                        onClick={() => setOpenCAR(it.code)}
                        className="text-[11px] text-cyan-300 hover:text-cyan-200 inline-flex items-center gap-1"
                        title="Generate Corrective Action Record"
                      >
                        <FileSignature className="w-3 h-3" /> Generate CAR
                      </button>
                      <button
                        onClick={() => api.exports.downloadCarPdf(it.code).catch(alert)}
                        className="text-[11px] text-slate-400 hover:text-slate-200 inline-flex items-center gap-1"
                        title="Download signed CAR as PDF"
                      >
                        <FileDown className="w-3 h-3" /> PDF
                      </button>
                    </div>
                  </div>
                  <span className={it.status === "Compliant" ? "pill-green" : it.status === "Partial" ? "pill-amber" : "pill-red"}>{it.status}</span>
                </li>
              ))}
            </ul>
            <div className="label-xs mt-4 flex items-center gap-2"><AlertTriangle className="w-3.5 h-3.5 text-amber-300" /> Gaps</div>
            <ul className="mt-2 space-y-1 text-xs text-slate-300">
              {r.gaps.length === 0 && <li className="text-emerald-300">No gaps.</li>}
              {r.gaps.map((g: string, i: number) => <li key={i}>• {g}</li>)}
            </ul>
            <div className="label-xs mt-4">Recommendations</div>
            <ul className="mt-2 space-y-1 text-xs text-slate-300">
              {r.recommendations.map((rec: string, i: number) => <li key={i}>▸ {rec}</li>)}
            </ul>
          </div>
        ))}
      </div>

      <CARModal regulationCode={openCAR} onClose={() => setOpenCAR(null)} />
    </div>
  );
}
