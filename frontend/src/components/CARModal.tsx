import { useEffect, useState } from "react";
import { X, Loader2, ShieldCheck, Calendar, User, Hash, FileText, Download } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../lib/api";

type Props = {
  regulationCode: string | null;
  onClose: () => void;
};

export default function CARModal({ regulationCode, onClose }: Props) {
  const [car, setCar] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!regulationCode) { setCar(null); setError(null); return; }
    let cancelled = false;
    (async () => {
      setLoading(true);
      setCar(null);
      setError(null);
      try {
        const res = await api.compliance.car(regulationCode);
        if (!cancelled) setCar(res);
      } catch (e: any) {
        if (!cancelled) setError(e.message || String(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [regulationCode]);

  function downloadJSON() {
    if (!car) return;
    const blob = new Blob([JSON.stringify(car, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${car.car_number || "CAR"}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const priorityClass: Record<string, string> = {
    Critical: "bg-rose-400/15 text-rose-300 border-rose-400/40",
    High: "bg-amber-400/15 text-amber-300 border-amber-400/40",
    Medium: "bg-cyan-400/15 text-cyan-300 border-cyan-400/40",
    Low: "bg-emerald-400/15 text-emerald-300 border-emerald-400/40",
  };

  return (
    <AnimatePresence>
      {regulationCode && (
        <>
          <motion.div
            className="fixed inset-0 bg-black/60 z-40"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            className="fixed inset-0 z-50 grid place-items-center p-4 pointer-events-none"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          >
            <motion.div
              className="pointer-events-auto w-full max-w-3xl max-h-[88vh] bg-ink-900 border border-white/10 rounded-2xl shadow-2xl flex flex-col"
              initial={{ y: 16, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 16, opacity: 0 }}
            >
              <div className="p-5 border-b border-white/10 flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="label-xs flex items-center gap-2"><ShieldCheck className="w-3.5 h-3.5 text-cyan-300" /> Corrective Action Record</div>
                  <div className="mt-1 font-semibold text-slate-100 text-lg truncate">
                    {loading ? `Generating CAR for ${regulationCode}…` : (car?.title || `CAR for ${regulationCode}`)}
                  </div>
                  {car && (
                    <div className="flex flex-wrap items-center gap-2 mt-2 text-xs">
                      <span className="pill-slate"><Hash className="w-3 h-3 inline mr-1" />{car.car_number}</span>
                      {car.priority && (
                        <span className={`px-2 py-0.5 rounded-full border ${priorityClass[car.priority] || "bg-slate-400/10 text-slate-300 border-slate-400/30"}`}>
                          {car.priority} priority
                        </span>
                      )}
                      {car.target_completion_date && (
                        <span className="pill-slate"><Calendar className="w-3 h-3 inline mr-1" />due {car.target_completion_date}</span>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-1">
                  {car && (
                    <button onClick={downloadJSON} title="Download CAR as JSON" className="p-2 rounded-lg hover:bg-white/5 text-slate-300 hover:text-cyan-200">
                      <Download className="w-4 h-4" />
                    </button>
                  )}
                  <button onClick={onClose} className="p-2 rounded-lg hover:bg-white/5 text-slate-300"><X className="w-4 h-4" /></button>
                </div>
              </div>

              <div className="flex-1 overflow-y-auto p-5 space-y-5">
                {loading && (
                  <div className="grid place-items-center py-12 text-slate-400">
                    <Loader2 className="w-6 h-6 animate-spin text-cyan-300" />
                    <div className="mt-3 text-sm">Synthesizing corrective action with PlantGPT…</div>
                  </div>
                )}
                {error && (
                  <div className="text-rose-300 p-3 rounded-xl bg-rose-400/5 border border-rose-400/30">{error}</div>
                )}

                {car && (
                  <>
                    <section>
                      <div className="label-xs">Problem Statement</div>
                      <p className="mt-2 text-sm text-slate-200 leading-relaxed">{car.problem_statement}</p>
                    </section>
                    {car.root_cause && (
                      <section>
                        <div className="label-xs">Root Cause</div>
                        <p className="mt-2 text-sm text-slate-200 leading-relaxed">{car.root_cause}</p>
                      </section>
                    )}
                    <section>
                      <div className="label-xs">Corrective Actions</div>
                      <ol className="mt-2 space-y-2">
                        {(car.corrective_actions || []).map((a: any, i: number) => (
                          <li key={i} className="p-3 rounded-xl bg-ink-800/80 border border-white/5">
                            <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                              <span>Step {a.step ?? i + 1}</span>
                              {a.timeline_days != null && <span className="pill-slate">{a.timeline_days} days</span>}
                            </div>
                            <div className="mt-1 text-sm text-slate-100">{a.action}</div>
                            {a.responsible_role && (
                              <div className="mt-1 text-xs text-cyan-200 flex items-center gap-1">
                                <User className="w-3 h-3" /> {a.responsible_role}
                              </div>
                            )}
                          </li>
                        ))}
                      </ol>
                    </section>
                    {car.verification_method && (
                      <section>
                        <div className="label-xs">Verification Method</div>
                        <p className="mt-2 text-sm text-slate-200 leading-relaxed">{car.verification_method}</p>
                      </section>
                    )}
                    {car.regulation_reference && (
                      <section>
                        <div className="label-xs">Regulation Reference</div>
                        <p className="mt-2 text-sm text-cyan-200">{car.regulation_reference}</p>
                      </section>
                    )}
                    {car.supporting_documents?.length > 0 && (
                      <section>
                        <div className="label-xs flex items-center gap-2"><FileText className="w-3.5 h-3.5" /> Supporting Documents</div>
                        <div className="mt-2 flex flex-wrap gap-2">
                          {car.supporting_documents.map((d: string) => (
                            <span key={d} className="pill-slate">{d}</span>
                          ))}
                        </div>
                      </section>
                    )}
                  </>
                )}
              </div>
            </motion.div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
