import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, Loader2, Lock, LogIn, AlertCircle } from "lucide-react";
import { api } from "../lib/api";
import { authStore, useAuth } from "../lib/auth";

export default function LoginPage() {
  const nav = useNavigate();
  const loc = useLocation();
  const auth = useAuth();
  const [email, setEmail] = useState("admin@omega.demo");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const from = (loc.state as any)?.from?.pathname || "/dashboard";

  // If already signed in, bounce straight to target
  if (auth.accessToken) {
    nav(from, { replace: true });
    return null;
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res: any = await api.auth.login(email.trim(), password);
      authStore.setSession({
        access_token: res.access_token,
        refresh_token: res.refresh_token,
        user: res.user,
        org: res.org,
        plant: res.plant,
      });
      nav(from, { replace: true });
    } catch (e: any) {
      const msg = String(e?.message || e);
      setError(msg.includes("401") ? "Invalid email or password." : msg);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-ink-950 via-ink-900 to-ink-950 text-slate-100">
      <div className="max-w-md mx-auto px-6 py-10">
        <button onClick={() => nav("/")} className="flex items-center gap-2 text-slate-400 hover:text-slate-100 text-sm">
          <ArrowLeft className="w-4 h-4" /> Back
        </button>

        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="card mt-6">
          <div className="flex items-center gap-3 mb-1">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-400 to-violet-500 grid place-items-center text-ink-950">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-slate-100">Sign in to KOGNOS</div>
              <div className="text-xs text-slate-400">Industrial Knowledge Operating System</div>
            </div>
          </div>

          <form onSubmit={submit} className="mt-5 space-y-3">
            <label className="block">
              <div className="text-xs text-slate-400 mb-1">Email</div>
              <input
                className="input w-full"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                required
              />
            </label>
            <label className="block">
              <div className="text-xs text-slate-400 mb-1">Password</div>
              <input
                className="input w-full"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </label>

            {error && (
              <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/40 flex items-center gap-2 text-rose-300 text-sm">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span className="break-words">{error}</span>
              </div>
            )}

            <button type="submit" disabled={busy} className="btn-primary w-full justify-center disabled:opacity-50">
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
              <span className="ml-2">{busy ? "Signing in…" : "Sign in"}</span>
            </button>
          </form>

          <div className="mt-4 text-center text-xs text-slate-400">
            No account yet?{" "}
            <Link to="/register" className="text-cyan-300 hover:text-cyan-200">Onboard your plant →</Link>
          </div>
        </motion.div>

        <div className="card mt-4 text-xs text-slate-400">
          <div className="text-slate-200 font-semibold mb-1">Demo credentials</div>
          <div><span className="text-slate-300">admin@omega.demo</span> · Admin@1234 <span className="text-slate-500">(refinery admin)</span></div>
          <div><span className="text-slate-300">engineer@omega.demo</span> · Engineer@1234 <span className="text-slate-500">(refinery engineer)</span></div>
        </div>
      </div>
    </div>
  );
}
