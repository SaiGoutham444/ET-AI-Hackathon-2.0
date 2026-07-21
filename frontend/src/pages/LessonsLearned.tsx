import { useEffect, useState } from "react";
import { BookOpenCheck, AlertTriangle, PlusCircle } from "lucide-react";
import { api } from "../lib/api";

export default function LessonsLearned() {
  const [patterns, setPatterns] = useState<any>(null);
  const [articles, setArticles] = useState<any[]>([]);
  const [form, setForm] = useState({ title: "", author: "", category: "Field Knowledge", content: "", tags: "" });

  useEffect(() => {
    refresh();
  }, []);

  function refresh() {
    api.lessons.patterns().then(setPatterns);
    api.lessons.articles().then(setArticles);
  }

  async function capture() {
    if (!form.title.trim() || !form.content.trim()) return;
    await api.lessons.capture({
      ...form,
      tags: form.tags.split(",").map((t) => t.trim()).filter(Boolean),
    });
    setForm({ title: "", author: "", category: "Field Knowledge", content: "", tags: "" });
    refresh();
  }

  return (
    <div className="space-y-5">
      <header>
        <div className="label-xs">Lessons Learned & Knowledge Preservation</div>
        <h1 className="text-3xl font-bold mt-1">Turn tribal knowledge into institutional memory.</h1>
        <p className="text-slate-400 mt-1 text-sm">Patterns from incidents · curated lessons · capture-on-the-fly for senior engineers.</p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="card lg:col-span-2">
          <div className="h-section mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-amber-300" /> Risk Alerts (from patterns)</div>
          {!patterns ? <div className="text-slate-400">Loading…</div> : (
            <>
              <ul className="space-y-2 text-sm">
                {patterns.alerts.length === 0 && <li className="text-emerald-300">No repeat-offender alerts.</li>}
                {patterns.alerts.map((a: any, i: number) => (
                  <li key={i} className="p-3 rounded-xl bg-ink-700/40 border border-white/5 flex items-center justify-between gap-2">
                    <span><span className="text-slate-100 font-semibold">{a.asset}</span> — {a.message}</span>
                    <span className={a.level === "High" ? "pill-amber" : "pill-violet"}>{a.level}</span>
                  </li>
                ))}
              </ul>
              <div className="label-xs mt-5">Pattern: incidents per asset</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {patterns.by_asset.map((b: any) => <span key={b.asset} className="pill-slate">{b.asset} × {b.count}</span>)}
              </div>
            </>
          )}
        </div>

        <div className="card">
          <div className="h-section mb-3 flex items-center gap-2"><PlusCircle className="w-4 h-4 text-cyan-300" /> Capture Knowledge</div>
          <div className="space-y-2">
            <input className="input" placeholder="Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <input className="input" placeholder="Author (e.g. Eng. ...)" value={form.author} onChange={(e) => setForm({ ...form, author: e.target.value })} />
            <select className="input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option>Field Knowledge</option>
              <option>Lessons Learned</option>
              <option>Compliance Practice</option>
              <option>Maintenance Tip</option>
            </select>
            <textarea className="input min-h-[120px]" placeholder="Capture the lesson, recipe, or tribal knowledge…" value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} />
            <input className="input" placeholder="Tags (comma separated)" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} />
            <button className="btn-primary w-full" onClick={capture}>Save to brain</button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="h-section mb-3 flex items-center gap-2"><BookOpenCheck className="w-4 h-4 text-emerald-300" /> Knowledge Articles ({articles.length})</div>
        <div className="grid md:grid-cols-2 gap-3">
          {articles.map((a) => (
            <div key={a.id} className="p-4 rounded-xl bg-ink-700/40 border border-white/5">
              <div className="font-semibold text-slate-100">{a.title}</div>
              <div className="text-xs text-slate-400 mt-1">{a.author} · {a.category}</div>
              <p className="text-sm text-slate-300 mt-2 whitespace-pre-wrap">{a.content}</p>
              <div className="mt-2 flex flex-wrap gap-1">
                {(a.tags || []).map((t: string) => <span key={t} className="pill-cyan">#{t}</span>)}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
