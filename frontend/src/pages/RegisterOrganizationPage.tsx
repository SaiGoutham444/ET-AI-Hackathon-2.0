import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Building2, Factory, Flame, Fuel, Pill, ChevronRight, ArrowLeft,
  AlertCircle, Sparkles, Check, Loader2,
} from "lucide-react";
import { api, IndustryOption } from "../lib/api";
import { authStore, useAuth } from "../lib/auth";

// Map icon strings from backend config to the lucide component we already ship.
const ICONS: Record<string, React.ComponentType<any>> = {
  Flame, Factory, Fuel, Pill, Building2,
};

type Step = "industry" | "organization" | "plant" | "admin" | "submitting" | "done";

export default function RegisterOrganizationPage() {
  const nav = useNavigate();
  const auth = useAuth();
  const [industries, setIndustries] = useState<IndustryOption[] | null>(null);
  const [step, setStep] = useState<Step>("industry");
  const [pickedIndustry, setPickedIndustry] = useState<IndustryOption | null>(null);
  const [orgName, setOrgName] = useState("");
  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [plantName, setPlantName] = useState("");
  const [city, setCity] = useState("");
  const [stateName, setStateName] = useState("");
  const [employees, setEmployees] = useState<number | "">("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.organizations.industries().then(setIndustries).catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    if (auth.accessToken && step !== "submitting" && step !== "done") {
      // Already signed in — redirect to dashboard
      nav("/dashboard", { replace: true });
    }
  }, [auth.accessToken, step, nav]);

  const passwordValid = useMemo(() => {
    if (password.length < 8) return false;
    if (!/[A-Z]/.test(password)) return false;
    if (!/[0-9]/.test(password)) return false;
    if (!/[^A-Za-z0-9]/.test(password)) return false;
    return true;
  }, [password]);

  const passwordMatch = password && password === confirm;
  const emailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contactEmail);

  async function submit() {
    if (!pickedIndustry) return;
    setStep("submitting");
    setError(null);
    try {
      const res: any = await api.organizations.register({
        org_name: orgName.trim(),
        industry_id: pickedIndustry.id,
        contact_name: contactName.trim(),
        contact_email: contactEmail.trim(),
        plant_name: plantName.trim(),
        plant_location_city: city.trim(),
        plant_location_state: stateName.trim(),
        admin_password: password,
        employee_count: employees === "" ? 0 : Number(employees),
      });
      authStore.setSession({
        access_token: res.access_token,
        refresh_token: res.refresh_token,
        user: res.user,
        org: res.org,
        plant: res.plant,
      });
      setStep("done");
      setTimeout(() => nav("/dashboard", { replace: true }), 1400);
    } catch (e: any) {
      setError(e.message || String(e));
      setStep("admin");
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-ink-950 via-ink-900 to-ink-950 text-slate-100">
      <div className="max-w-5xl mx-auto px-6 py-8">
        <header className="flex items-center justify-between">
          <button onClick={() => nav("/")} className="flex items-center gap-2 text-slate-400 hover:text-slate-100 text-sm">
            <ArrowLeft className="w-4 h-4" /> Back to landing
          </button>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span className={stepIndicator(step, "industry")}>1. Industry</span>
            <ChevronRight className="w-3 h-3" />
            <span className={stepIndicator(step, "organization")}>2. Organization</span>
            <ChevronRight className="w-3 h-3" />
            <span className={stepIndicator(step, "plant")}>3. Plant</span>
            <ChevronRight className="w-3 h-3" />
            <span className={stepIndicator(step, "admin")}>4. Admin</span>
          </div>
        </header>

        <div className="mt-6 mb-8">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">Bring your plant online.</h1>
          <p className="text-slate-400 mt-2 text-sm">
            KOGNOS spins up a fully-populated industrial knowledge OS in a single API call —
            industry-specific compliance, assets, incidents, and SOPs are seeded automatically.
          </p>
        </div>

        {error && (
          <div className="mb-6 p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 flex items-center gap-2 text-rose-300 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span className="break-words">{error}</span>
          </div>
        )}

        {step === "industry" && (
          <IndustryPicker
            industries={industries}
            onPick={(i) => { setPickedIndustry(i); setStep("organization"); }}
          />
        )}

        {step === "organization" && pickedIndustry && (
          <SectionCard title={`Organization details`} subtitle={`Industry: ${pickedIndustry.name}`}>
            <div className="grid sm:grid-cols-2 gap-4">
              <Field label="Organization name" placeholder="e.g. VSP Steel Private Limited"
                value={orgName} onChange={setOrgName} />
              <Field label="Primary contact name" placeholder="e.g. Rajesh Kumar"
                value={contactName} onChange={setContactName} />
              <Field label="Contact email" type="email" placeholder="you@company.com"
                value={contactEmail} onChange={setContactEmail}
                error={contactEmail && !emailValid ? "Enter a valid email address" : undefined} />
            </div>
            <StepNav
              onBack={() => setStep("industry")}
              onNext={() => setStep("plant")}
              nextDisabled={!orgName.trim() || !contactName.trim() || !emailValid}
            />
          </SectionCard>
        )}

        {step === "plant" && pickedIndustry && (
          <SectionCard title="First plant" subtitle="You can add more plants after onboarding.">
            <div className="grid sm:grid-cols-2 gap-4">
              <Field label="Plant name" placeholder="e.g. Visakhapatnam Hot Strip Mill"
                value={plantName} onChange={setPlantName} />
              <Field label="Employees (approx)" type="number" placeholder="e.g. 1200"
                value={String(employees)} onChange={(v) => setEmployees(v === "" ? "" : Number(v))} />
              <Field label="City" placeholder="e.g. Visakhapatnam"
                value={city} onChange={setCity} />
              <Field label="State / region" placeholder="e.g. Andhra Pradesh"
                value={stateName} onChange={setStateName} />
            </div>
            <StepNav
              onBack={() => setStep("organization")}
              onNext={() => setStep("admin")}
              nextDisabled={!plantName.trim()}
            />
          </SectionCard>
        )}

        {step === "admin" && pickedIndustry && (
          <SectionCard title="Set an admin password" subtitle={`This becomes the first org_admin for ${orgName}.`}>
            <div className="grid sm:grid-cols-2 gap-4">
              <Field label="Password" type="password" placeholder="Min 8 chars, upper, digit, special"
                value={password} onChange={setPassword}
                hint={passwordValid ? "Password OK ✓" : "Needs 8+ chars, uppercase, digit, and special char"}
                error={password && !passwordValid ? "Password doesn't meet requirements" : undefined} />
              <Field label="Confirm password" type="password" placeholder="Repeat the password"
                value={confirm} onChange={setConfirm}
                error={confirm && !passwordMatch ? "Passwords don't match" : undefined} />
            </div>
            <div className="mt-5 p-4 rounded-xl bg-cyan-400/5 border border-cyan-400/20 text-sm text-slate-300">
              <div className="font-semibold text-slate-100 flex items-center gap-2 mb-1">
                <Sparkles className="w-4 h-4 text-cyan-300" /> What happens next
              </div>
              You'll be signed in as <span className="text-slate-100 font-medium">{contactEmail}</span> and land
              on a dashboard pre-seeded with <span className="text-cyan-300">{pickedIndustry.name.toLowerCase()} assets, incidents, SOPs, and compliance rules</span>.
              No manual setup required.
            </div>
            <StepNav
              onBack={() => setStep("plant")}
              onNext={submit}
              nextLabel="Create organization"
              nextDisabled={!passwordValid || !passwordMatch}
            />
          </SectionCard>
        )}

        {step === "submitting" && (
          <div className="card mt-6 flex items-center gap-3 text-slate-200">
            <Loader2 className="w-5 h-5 animate-spin text-cyan-300" />
            Provisioning {orgName}… seeding {pickedIndustry?.name.toLowerCase()} assets, incidents, and compliance rules.
          </div>
        )}

        {step === "done" && (
          <div className="card mt-6 flex items-center gap-3 text-emerald-300">
            <Check className="w-5 h-5" />
            Success. Redirecting to your dashboard…
          </div>
        )}
      </div>
    </div>
  );
}


function IndustryPicker({
  industries, onPick,
}: {
  industries: IndustryOption[] | null;
  onPick: (i: IndustryOption) => void;
}) {
  if (industries === null) {
    return <div className="card text-slate-400 text-sm mt-6">Loading industry catalog…</div>;
  }
  if (industries.length === 0) {
    return <div className="card text-slate-400 text-sm mt-6">No industry configs found on the server.</div>;
  }
  return (
    <div className="mt-6">
      <h2 className="text-lg font-semibold text-slate-100 mb-1">Which industry are you in?</h2>
      <p className="text-xs text-slate-400 mb-4">
        Each package ships its own vocabulary, KPIs, regulations, and seed data. Adding a new industry is a config-only change.
      </p>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {industries.map((i) => {
          const Icon = ICONS[i.icon] || Building2;
          return (
            <motion.button
              key={i.id}
              onClick={() => onPick(i)}
              whileHover={{ y: -2 }}
              className="card text-left h-full transition-all hover:border-cyan-400/50 group cursor-pointer"
              style={{
                borderColor: undefined,
                boxShadow: `0 0 0 1px ${i.color_theme.primary}22 inset`,
              }}
            >
              <div
                className="w-11 h-11 rounded-xl grid place-items-center mb-3"
                style={{ backgroundColor: `${i.color_theme.primary}22`, color: i.color_theme.primary }}
              >
                <Icon className="w-5 h-5" />
              </div>
              <div className="font-semibold text-slate-100">{i.name}</div>
              <div className="text-xs text-slate-400 mt-1 line-clamp-3">{i.tagline}</div>
              <div className="mt-3 flex items-center gap-1 text-xs text-cyan-300 group-hover:text-cyan-200">
                Choose <ChevronRight className="w-3.5 h-3.5" />
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}


function SectionCard({ title, subtitle, children }: { title: string; subtitle?: string; children: React.ReactNode }) {
  return (
    <motion.div className="card mt-6" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}>
      <div>
        <h2 className="text-lg font-semibold text-slate-100">{title}</h2>
        {subtitle && <div className="text-xs text-slate-400 mt-0.5">{subtitle}</div>}
      </div>
      <div className="mt-4">{children}</div>
    </motion.div>
  );
}


function Field({
  label, value, onChange, type = "text", placeholder, hint, error,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  placeholder?: string;
  hint?: string;
  error?: string;
}) {
  return (
    <label className="block">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <input
        className={`input w-full ${error ? "border-rose-400/60" : ""}`}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
      {(hint || error) && (
        <div className={`mt-1 text-[11px] ${error ? "text-rose-300" : "text-slate-500"}`}>
          {error || hint}
        </div>
      )}
    </label>
  );
}


function StepNav({
  onBack, onNext, nextDisabled, nextLabel = "Continue",
}: {
  onBack: () => void;
  onNext: () => void;
  nextDisabled?: boolean;
  nextLabel?: string;
}) {
  return (
    <div className="mt-6 flex items-center justify-between">
      <button className="text-sm text-slate-400 hover:text-slate-200" onClick={onBack}>
        ← Back
      </button>
      <button
        className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
        disabled={nextDisabled}
        onClick={onNext}
      >
        {nextLabel} <ChevronRight className="w-4 h-4 ml-1 inline" />
      </button>
    </div>
  );
}


function stepIndicator(current: Step, target: Step): string {
  const order: Step[] = ["industry", "organization", "plant", "admin", "submitting", "done"];
  const ci = order.indexOf(current);
  const ti = order.indexOf(target);
  if (ci === ti) return "text-cyan-300 font-semibold";
  if (ci > ti) return "text-emerald-400";
  return "text-slate-500";
}
