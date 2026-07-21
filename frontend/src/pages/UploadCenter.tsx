import { useEffect, useRef, useState } from "react";
import { UploadCloud, FileText, CheckCircle2, Loader2, AlertTriangle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../lib/api";
import { fmtDate } from "../lib/utils";

const DOC_TYPES = ["Document", "SOP", "Incident Report", "Audit Report", "Maintenance Log", "Engineer Note", "Lessons Learned"];

const PIPELINE_STAGES: { key: string; label: string; hint: string }[] = [
  { key: "start", label: "Receiving", hint: "Buffering the upload" },
  { key: "parse", label: "Parsing", hint: "PyMuPDF / docx / OCR" },
  { key: "chunk", label: "Chunking", hint: "Recursive splitter, 600 chars" },
  { key: "entities", label: "Entities", hint: "Tags, incidents, SOPs, regs" },
  { key: "persist", label: "Persist", hint: "Save to SQLite" },
  { key: "embed", label: "Embed", hint: "Vector store add" },
  { key: "graph", label: "Graph", hint: "Knowledge-graph link" },
];

type StageEvent = {
  type: "stage" | "complete" | "error";
  stage?: string;
  progress?: number;
  message?: string;
  doc?: any;
};

export default function UploadCenter() {
  const [docs, setDocs] = useState<any[]>([]);
  const [docType, setDocType] = useState("Document");
  const [busy, setBusy] = useState(false);
  const [last, setLast] = useState<any>(null);
  const [events, setEvents] = useState<StageEvent[]>([]);
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => { refresh(); }, []);

  function refresh() {
    api.documents.list().then(setDocs).catch(() => {});
  }

  async function onUpload(file: File) {
    setBusy(true);
    setError(null);
    setLast(null);
    setEvents([]);
    setCurrentStage("start");
    try {
      await api.documents.uploadStream(file, docType, (ev: StageEvent) => {
        setEvents((prev) => [...prev, ev]);
        if (ev.type === "stage" && ev.stage) setCurrentStage(ev.stage);
        if (ev.type === "complete") {
          setLast(ev.doc);
          setCurrentStage("done");
        }
        if (ev.type === "error") {
          setError(ev.message || "Unknown error");
        }
      });
      refresh();
    } catch (e: any) {
      setError(e.message || String(e));
    } finally {
      setBusy(false);
    }
  }

  function stageStatus(key: string): "pending" | "active" | "done" {
    if (!currentStage) return "pending";
    if (currentStage === "done") return "done";
    const order = PIPELINE_STAGES.findIndex((s) => s.key === currentStage);
    const me = PIPELINE_STAGES.findIndex((s) => s.key === key);
    if (me < order) return "done";
    if (me === order) return "active";
    return "pending";
  }

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Universal Document Ingestion</div>
        <h1 className="text-3xl font-bold mt-1">Upload Center</h1>
        <p className="text-slate-400 mt-1 text-sm">
          Drop a PDF / DOCX / XLSX / CSV / EML / image — watch the pipeline run in real time:
          parse → chunk → entity-extract → embed → graph-link.
        </p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 card">
          <div
            onClick={() => fileRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files?.[0]; if (f) onUpload(f); }}
            className="border-2 border-dashed border-white/10 hover:border-cyan-400/40 rounded-2xl p-12 text-center cursor-pointer transition-all"
          >
            <UploadCloud className="w-10 h-10 mx-auto text-cyan-300" />
            <div className="mt-3 font-semibold">Drag & drop, or click to upload</div>
            <div className="text-xs text-slate-400 mt-1">PDF · DOCX · TXT · XLSX · CSV · EML · PNG/JPG (OCR)</div>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.txt,.docx,.xlsx,.xlsm,.csv,.eml,.mbox,.png,.jpg,.jpeg,.tif,.tiff,.bmp"
              className="hidden"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) onUpload(f); }}
            />
          </div>

          {/* Stage tracker — visible while running OR shows the final completed state */}
          <AnimatePresence>
            {(busy || last) && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-5 overflow-hidden"
              >
                <div className="grid grid-cols-7 gap-2">
                  {PIPELINE_STAGES.map((s, i) => {
                    const status = stageStatus(s.key);
                    return (
                      <div
                        key={s.key}
                        className={`p-3 rounded-xl border ${
                          status === "active"
                            ? "border-cyan-400/60 bg-cyan-400/10"
                            : status === "done"
                            ? "border-emerald-400/40 bg-emerald-400/5"
                            : "border-white/5 bg-ink-700/40"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="text-[10px] uppercase tracking-wide text-slate-400">{i + 1}</div>
                          {status === "active" && <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-300" />}
                          {status === "done" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />}
                        </div>
                        <div className={`mt-1 text-xs font-semibold ${status === "pending" ? "text-slate-400" : "text-slate-100"}`}>{s.label}</div>
                        <div className="text-[10px] text-slate-400 mt-0.5 truncate">{s.hint}</div>
                      </div>
                    );
                  })}
                </div>
                {events.length > 0 && (
                  <div className="mt-3 max-h-40 overflow-y-auto p-3 rounded-xl bg-ink-700/40 border border-white/5 text-xs space-y-1 font-mono">
                    {events.filter((e) => e.message).map((e, i) => (
                      <div key={i} className={e.type === "error" ? "text-rose-300" : e.type === "complete" ? "text-emerald-300" : "text-slate-300"}>
                        <span className="text-slate-500">[{e.stage || e.type}]</span> {e.message}
                      </div>
                    ))}
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          {error && (
            <div className="mt-4 p-3 rounded-xl bg-rose-400/5 border border-rose-400/30 text-rose-200 text-sm flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> {error}
            </div>
          )}
          {last && (
            <div className="mt-4 p-4 rounded-xl bg-emerald-400/5 border border-emerald-400/20">
              <div className="flex items-center gap-2 text-emerald-300 font-semibold"><CheckCircle2 className="w-4 h-4" /> Ingested {last.filename}</div>
              <div className="text-xs text-slate-300 mt-2">{last.chunk_count} chunks · {last.page_count} pages · entities extracted: {Object.entries(last.entities || {}).filter(([_, v]) => (v as any[]).length).map(([k, v]) => `${k}:${(v as any[]).length}`).join(" · ") || "none"}</div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="h-section mb-3">Document Type</div>
          <div className="grid grid-cols-2 gap-2">
            {DOC_TYPES.map((t) => (
              <button
                key={t}
                onClick={() => setDocType(t)}
                className={`text-left text-xs px-3 py-2 rounded-lg border ${docType === t ? "border-cyan-400/50 bg-cyan-400/10 text-cyan-200" : "border-white/5 text-slate-300 hover:bg-white/5"}`}
              >
                {t}
              </button>
            ))}
          </div>
          <div className="label-xs mt-5">Pipeline</div>
          <ol className="text-xs text-slate-400 mt-2 space-y-1 list-decimal list-inside">
            <li>Parse (PyMuPDF / docx / OCR fallback)</li>
            <li>Chunk (recursive splitter, overlap 80)</li>
            <li>Entity-extract (regex + spaCy-ready)</li>
            <li>Persist to SQLite</li>
            <li>Embed → vector store (Chroma / in-mem)</li>
            <li>Link DOC node into knowledge graph (NetworkX)</li>
          </ol>
        </div>
      </div>

      <div className="card">
        <div className="h-section mb-3">Ingested Documents ({docs.length})</div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-slate-400">
              <tr className="text-left">
                <th className="py-2 pr-4">File</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Chunks</th>
                <th className="py-2 pr-4">Pages</th>
                <th className="py-2 pr-4">Uploaded</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4"></th>
              </tr>
            </thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id} className="border-t border-white/5">
                  <td className="py-2 pr-4 font-medium text-slate-200 flex items-center gap-2"><FileText className="w-4 h-4 text-cyan-300" /> {d.filename}</td>
                  <td className="py-2 pr-4 text-slate-300">{d.doc_type}</td>
                  <td className="py-2 pr-4 text-slate-300">{d.chunk_count}</td>
                  <td className="py-2 pr-4 text-slate-300">{d.page_count}</td>
                  <td className="py-2 pr-4 text-slate-400">{fmtDate(d.uploaded_at)}</td>
                  <td className="py-2 pr-4"><span className="pill-green">{d.status}</span></td>
                  <td className="py-2 pr-4">
                    <a
                      className="text-cyan-300 hover:text-cyan-200 text-xs"
                      href={api.documents.downloadUrl(d.id)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      open
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
