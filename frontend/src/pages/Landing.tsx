import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Brain, Share2, Wrench, ShieldCheck, Zap, Boxes, AlertTriangle, BookOpenCheck } from "lucide-react";

const FEATURES = [
  { icon: Brain, title: "PlantGPT (GraphRAG)", text: "Ask anything about your plant in natural language. Backed by your documents, asset graph, and incident history." },
  { icon: Share2, title: "Knowledge Graph", text: "Every asset, incident, SOP, and regulation linked into a queryable industrial brain — not just a doc store." },
  { icon: Wrench, title: "Predictive Maintenance", text: "Health scores, failure-risk gauges, RUL projections, and prescriptive recommendations per asset." },
  { icon: ShieldCheck, title: "Compliance Center", text: "OISD, Factory Act, and PESO scoring with gap narratives, evidence trails, and audit-ready exports." },
  { icon: AlertTriangle, title: "AI Incident Analyzer", text: "5-Why, Fishbone, timeline, root cause, and CAPA — generated end-to-end from your incident corpus." },
  { icon: Boxes, title: "Digital Twin", text: "Interactive plant layout. Click any asset to see history, incidents, SOPs, and live relationships." },
  { icon: Zap, title: "Failure Impact Simulator", text: "What happens if P101 fails tomorrow? Cascade analysis, downtime, production loss, recommended actions." },
  { icon: BookOpenCheck, title: "Knowledge Preservation", text: "Capture tribal knowledge from senior engineers and turn it into searchable, citable institutional memory." },
];

const STATS = [
  { v: "8", l: "Specialized Agents" },
  { v: "<3s", l: "Answer Latency" },
  { v: ">95%", l: "Entity Extraction" },
  { v: ">90%", l: "Compliance Detection" },
];

export default function Landing() {
  return (
    <div className="min-h-screen relative overflow-hidden">
      <div className="absolute inset-0 -z-10 bg-grid-fade" />

      {/* Hero */}
      <header className="px-6 md:px-12 py-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-cyan-400 to-violet-500 grid place-items-center text-ink-950 font-extrabold">IB</div>
          <div>
            <div className="font-bold tracking-tight text-slate-100">Industrial Brain AI</div>
            <div className="text-[11px] text-slate-400">OMEGA REFINERY • ET AI Hackathon 2026</div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/login" className="btn-ghost text-sm">Sign In</Link>
          <Link to="/register" className="btn-ghost text-sm">Onboard Your Plant</Link>
          <Link to="/dashboard" className="btn-primary">Launch Console</Link>
        </div>
      </header>

      <section className="px-6 md:px-12 pt-12 pb-20 max-w-6xl mx-auto text-center">
        <motion.div
          initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full glass text-xs text-cyan-300"
        >
          <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 animate-pulse" />
          AI-Powered Industrial Knowledge Operating System
        </motion.div>
        <motion.h1
          initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.1 }}
          className="mt-6 text-5xl md:text-7xl font-extrabold tracking-tight leading-[1.05] bg-gradient-to-r from-slate-50 via-cyan-200 to-violet-300 bg-clip-text text-transparent"
        >
          Ask Anything <br /> About Your Plant.
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.2 }}
          className="mt-6 text-lg text-slate-300 max-w-2xl mx-auto"
        >
          Transform scattered SOPs, incident reports, audit findings, and tribal knowledge into a unified
          GraphRAG-powered brain. PlantGPT answers with confidence, sources, and graph evidence — not hallucinations.
        </motion.p>
        <motion.div
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6, delay: 0.3 }}
          className="mt-10 flex flex-wrap items-center justify-center gap-3"
        >
          <Link to="/register" className="btn-primary">Create Your Organization →</Link>
          <Link to="/plantgpt" className="btn-ghost">Try PlantGPT (Demo)</Link>
          <Link to="/graph" className="btn-ghost">Explore Knowledge Graph</Link>
        </motion.div>

        <div className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-4">
          {STATS.map((s) => (
            <div key={s.l} className="card text-center">
              <div className="text-3xl font-extrabold bg-gradient-to-r from-cyan-300 to-violet-300 bg-clip-text text-transparent">{s.v}</div>
              <div className="text-xs text-slate-400 mt-1">{s.l}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="px-6 md:px-12 pb-24 max-w-7xl mx-auto">
        <div className="text-center mb-10">
          <div className="label-xs">The Platform</div>
          <h2 className="text-3xl md:text-4xl font-bold mt-2">Twelve modules. One industrial brain.</h2>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <motion.div key={title} whileHover={{ y: -4 }} className="card">
              <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-cyan-400/20 to-violet-500/20 grid place-items-center">
                <Icon className="w-5 h-5 text-cyan-300" />
              </div>
              <div className="mt-4 font-semibold text-slate-100">{title}</div>
              <div className="mt-1 text-sm text-slate-400">{text}</div>
            </motion.div>
          ))}
        </div>
      </section>

      <footer className="px-6 md:px-12 py-8 border-t border-white/5 text-xs text-slate-400 flex flex-wrap items-center justify-between gap-2">
        <div>© 2026 Industrial Brain AI — ET AI Hackathon Problem Statement 8</div>
        <div>FastAPI · ChromaDB · NetworkX · Ollama · React · React Flow · Recharts</div>
      </footer>
    </div>
  );
}
