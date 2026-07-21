import { useEffect, useState } from "react";
import { X, FileText, Download, Hash, ExternalLink } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../lib/api";

type Props = {
  filename: string | null;
  highlightTerms?: string[];   // bold these tokens in the chunk text
  onClose: () => void;
};

export default function SourceDrawer({ filename, highlightTerms = [], onClose }: Props) {
  const [doc, setDoc] = useState<any>(null);
  const [chunks, setChunks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!filename) {
      setDoc(null); setChunks([]); setError(null);
      return;
    }
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const found = await api.documents.findByName(filename);
        if (!found) throw new Error(`Document "${filename}" is in the vector store but not in the documents table yet`);
        const data = await api.documents.chunks(found.id);
        if (cancelled) return;
        setDoc(found);
        setChunks(data.chunks || []);
      } catch (e: any) {
        if (!cancelled) setError(e.message || String(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [filename]);

  const highlight = (text: string) => {
    if (!highlightTerms.length) return text;
    let out = text;
    for (const t of Array.from(new Set(highlightTerms))) {
      if (!t || t.length < 3) continue;
      const re = new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi");
      out = out.replace(re, "‹‹$1››");
    }
    // turn the markers into bold spans
    const parts = out.split(/‹‹|››/);
    return parts.map((p, i) => i % 2 === 1 ? <strong key={i} className="text-cyan-200 bg-cyan-400/10 rounded px-0.5">{p}</strong> : <span key={i}>{p}</span>);
  };

  return (
    <AnimatePresence>
      {filename && (
        <>
          <motion.div
            className="fixed inset-0 bg-black/50 z-40"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            className="fixed right-0 top-0 h-full w-full sm:w-[480px] z-50 bg-ink-900 border-l border-white/10 shadow-2xl flex flex-col"
            initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 280, damping: 28 }}
          >
            <div className="p-4 border-b border-white/10 flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="label-xs flex items-center gap-2"><FileText className="w-3.5 h-3.5 text-cyan-300" /> Cited source</div>
                <div className="mt-1 font-semibold text-slate-100 truncate">{filename}</div>
                {doc && (
                  <div className="text-xs text-slate-400 mt-0.5">
                    {doc.doc_type} · {doc.chunk_count} chunks · {doc.page_count} pages
                  </div>
                )}
              </div>
              <div className="flex items-center gap-1">
                {doc && (
                  <a
                    href={api.documents.downloadUrl(doc.id)}
                    target="_blank"
                    rel="noreferrer"
                    title="Open original file"
                    className="p-2 rounded-lg hover:bg-white/5 text-slate-300 hover:text-cyan-200"
                  >
                    <ExternalLink className="w-4 h-4" />
                  </a>
                )}
                {doc && (
                  <a
                    href={api.documents.downloadUrl(doc.id)}
                    download
                    title="Download original file"
                    className="p-2 rounded-lg hover:bg-white/5 text-slate-300 hover:text-cyan-200"
                  >
                    <Download className="w-4 h-4" />
                  </a>
                )}
                <button onClick={onClose} className="p-2 rounded-lg hover:bg-white/5 text-slate-300"><X className="w-4 h-4" /></button>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {loading && (
                <div className="text-slate-400 text-sm">Loading chunks…</div>
              )}
              {error && (
                <div className="text-rose-300 text-sm p-3 rounded-xl bg-rose-400/5 border border-rose-400/30">{error}</div>
              )}
              {!loading && !error && chunks.length === 0 && (
                <div className="text-slate-400 text-sm">
                  No indexed chunks were found for this file. It may have been removed from the vector store, or this is a citation from an evidence document not currently in the corpus.
                </div>
              )}
              {chunks.map((c) => (
                <div key={c.chunk_index} className="p-3 rounded-xl bg-ink-800/80 border border-white/5">
                  <div className="flex items-center gap-2 text-[11px] text-slate-400 mb-2">
                    <Hash className="w-3 h-3" />
                    <span>chunk #{c.chunk_index}</span>
                  </div>
                  <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-wrap">
                    {highlight(c.text)}
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
