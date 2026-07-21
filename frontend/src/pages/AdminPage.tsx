import { useEffect, useMemo, useState } from "react";
import {
  Users, UserPlus, Shield, Building2, ClipboardList, Copy, Check,
  Loader2, AlertCircle, X,
} from "lucide-react";
import { motion } from "framer-motion";
import {
  api, AdminUser, AdminPlant, AuditEntry, InviteResponse,
} from "../lib/api";
import { useAuth } from "../lib/auth";

const ROLES = ["org_admin", "engineer", "supervisor", "field_tech"];

export default function AdminPage() {
  const auth = useAuth();
  const isAdmin = auth.user?.role === "org_admin" || auth.user?.role === "platform_admin";

  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [plants, setPlants] = useState<AdminPlant[] | null>(null);
  const [audit, setAudit] = useState<AuditEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [tab, setTab] = useState<"users" | "plants" | "audit">("users");

  async function refreshAll() {
    if (!auth.accessToken || !isAdmin) return;
    setError(null);
    try {
      const [u, p, a] = await Promise.all([
        api.admin.users(), api.admin.plants(), api.admin.auditLog(50),
      ]);
      setUsers(u); setPlants(p); setAudit(a);
    } catch (e: any) {
      setError(e.message || String(e));
    }
  }
  useEffect(() => { refreshAll(); }, [auth.accessToken, isAdmin]);

  if (!auth.accessToken) {
    return (
      <div className="card text-slate-300">
        Sign in as an org_admin to manage users, plants, and audit log.
      </div>
    );
  }
  if (!isAdmin) {
    return (
      <div className="card border-rose-500/30">
        <div className="flex items-center gap-2 text-rose-300 font-semibold">
          <Shield className="w-4 h-4" /> org_admin role required
        </div>
        <div className="text-sm text-slate-400 mt-2">
          You're signed in as <span className="text-slate-100">{auth.user?.role}</span>.
          Ask your org admin to upgrade your role from the Team tab.
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="label-xs" style={{ color: "var(--industry-primary)" }}>Administration</div>
          <h1 className="text-3xl font-bold mt-1">{auth.org?.name} — Admin Console</h1>
          <p className="text-slate-400 mt-1 text-sm">
            Manage your team, add plants, and review the audit trail.
          </p>
        </div>
        <button className="btn-primary" onClick={() => setInviteOpen(true)}>
          <UserPlus className="w-4 h-4 mr-1" /> Invite user
        </button>
      </header>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 flex items-center gap-2 text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" /><span className="break-words">{error}</span>
        </div>
      )}

      <nav className="flex gap-1 border-b border-white/5">
        {[
          { id: "users",  label: "Team",     icon: Users,         count: users?.length },
          { id: "plants", label: "Plants",   icon: Building2,     count: plants?.length },
          { id: "audit",  label: "Audit log",icon: ClipboardList, count: audit?.length },
        ].map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id as any)}
              className={`px-4 py-2 flex items-center gap-2 text-sm border-b-2 -mb-px ${
                active ? "text-slate-100" : "text-slate-400 hover:text-slate-200 border-transparent"
              }`}
              style={active ? { borderColor: "var(--industry-primary)" } : undefined}
            >
              <Icon className="w-4 h-4" /> {t.label}
              {typeof t.count === "number" && (
                <span className="ml-1 text-xs text-slate-500">({t.count})</span>
              )}
            </button>
          );
        })}
      </nav>

      {tab === "users" && (
        <UsersTable
          users={users}
          currentUserId={auth.user?.id}
          onChangeRole={async (id, role) => {
            try { await api.admin.changeRole(id, role); await refreshAll(); }
            catch (e: any) { setError(e.message || String(e)); }
          }}
          onDeactivate={async (id) => {
            if (!confirm("Deactivate this user? They will lose access immediately.")) return;
            try { await api.admin.deactivate(id); await refreshAll(); }
            catch (e: any) { setError(e.message || String(e)); }
          }}
        />
      )}

      {tab === "plants" && <PlantsTable plants={plants} />}

      {tab === "audit" && <AuditTable entries={audit} />}

      {inviteOpen && (
        <InviteDialog
          plants={plants ?? []}
          defaultPlantId={auth.plant?.id}
          onClose={() => setInviteOpen(false)}
          onInvited={async () => { setInviteOpen(false); await refreshAll(); }}
        />
      )}
    </div>
  );
}


function UsersTable({
  users, currentUserId, onChangeRole, onDeactivate,
}: {
  users: AdminUser[] | null;
  currentUserId?: number;
  onChangeRole: (id: number, role: string) => void | Promise<void>;
  onDeactivate: (id: number) => void | Promise<void>;
}) {
  if (users === null) return <div className="card text-slate-400 text-sm">Loading…</div>;
  if (users.length === 0) return <div className="card text-slate-400 text-sm">No users yet.</div>;
  return (
    <div className="card overflow-hidden p-0">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-white/[0.03] text-xs text-slate-400 uppercase">
            <tr>
              <Th>Name</Th><Th>Email</Th><Th>Role</Th><Th>Status</Th>
              <Th>Last login</Th><Th className="text-right">Actions</Th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-t border-white/5">
                <Td className="text-slate-100 font-medium">{u.name}</Td>
                <Td className="text-slate-300">{u.email}</Td>
                <Td>
                  <select
                    disabled={u.id === currentUserId}
                    className="bg-ink-800 border border-white/10 rounded-md px-2 py-1 text-xs text-slate-200 disabled:opacity-50"
                    value={u.role}
                    onChange={(e) => onChangeRole(u.id, e.target.value)}
                  >
                    {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                    {!ROLES.includes(u.role) && <option value={u.role}>{u.role}</option>}
                  </select>
                </Td>
                <Td>
                  {u.is_active
                    ? <span className="pill-green">Active</span>
                    : <span className="text-xs text-slate-500">Deactivated</span>}
                </Td>
                <Td className="text-slate-400 text-xs">
                  {u.last_login ? new Date(u.last_login).toLocaleString() : "never"}
                </Td>
                <Td className="text-right">
                  {u.id !== currentUserId && u.is_active && (
                    <button
                      onClick={() => onDeactivate(u.id)}
                      className="text-xs text-rose-300 hover:text-rose-200"
                    >
                      Deactivate
                    </button>
                  )}
                </Td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}


function PlantsTable({ plants }: { plants: AdminPlant[] | null }) {
  if (plants === null) return <div className="card text-slate-400 text-sm">Loading…</div>;
  if (plants.length === 0) return <div className="card text-slate-400 text-sm">No plants.</div>;
  return (
    <div className="card overflow-hidden p-0">
      <table className="w-full text-sm">
        <thead className="bg-white/[0.03] text-xs text-slate-400 uppercase">
          <tr><Th>Name</Th><Th>Location</Th><Th>Employees</Th><Th>Status</Th></tr>
        </thead>
        <tbody>
          {plants.map((p) => (
            <tr key={p.id} className="border-t border-white/5">
              <Td className="text-slate-100 font-medium">{p.name}</Td>
              <Td className="text-slate-300">
                {[p.location_city, p.location_state].filter(Boolean).join(", ") || "—"}
              </Td>
              <Td className="text-slate-300">{p.employee_count || "—"}</Td>
              <Td>{p.is_active
                ? <span className="pill-green">Active</span>
                : <span className="text-xs text-slate-500">Inactive</span>}</Td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


function AuditTable({ entries }: { entries: AuditEntry[] | null }) {
  if (entries === null) return <div className="card text-slate-400 text-sm">Loading…</div>;
  if (entries.length === 0) return <div className="card text-slate-400 text-sm">No audit entries.</div>;
  return (
    <div className="card overflow-hidden p-0 max-h-[70vh] overflow-y-auto">
      <table className="w-full text-sm">
        <thead className="bg-white/[0.03] text-xs text-slate-400 uppercase sticky top-0">
          <tr><Th>Time</Th><Th>Actor</Th><Th>Action</Th><Th>Target</Th><Th>Details</Th></tr>
        </thead>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id} className="border-t border-white/5">
              <Td className="text-xs text-slate-400 whitespace-nowrap">
                {e.at ? new Date(e.at).toLocaleString() : "—"}
              </Td>
              <Td className="text-slate-300">{e.user_id ?? "system"}</Td>
              <Td>
                <span className={e.success ? "text-slate-100" : "text-rose-300"}>{e.action}</span>
              </Td>
              <Td className="text-slate-400 text-xs">
                {e.resource_type ? `${e.resource_type}:${e.resource_id}` : "—"}
              </Td>
              <Td className="text-slate-400 text-xs max-w-md truncate">
                <span title={JSON.stringify(e.meta)}>
                  {e.meta ? JSON.stringify(e.meta).slice(0, 120) : ""}
                </span>
              </Td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


function InviteDialog({
  plants, defaultPlantId, onClose, onInvited,
}: {
  plants: AdminPlant[];
  defaultPlantId?: number;
  onClose: () => void;
  onInvited: () => void;
}) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("engineer");
  const [plantId, setPlantId] = useState<number | undefined>(defaultPlantId);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InviteResponse | null>(null);
  const [copied, setCopied] = useState(false);

  const emailValid = useMemo(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email), [email]);

  async function submit() {
    if (!name.trim() || !emailValid) return;
    setBusy(true); setError(null);
    try {
      const res = await api.admin.invite({
        name: name.trim(), email: email.trim().toLowerCase(),
        role, plant_id: plantId,
      });
      setResult(res);
    } catch (e: any) {
      setError(e.message || String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/60 p-4">
      <motion.div
        initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md card relative"
      >
        <button onClick={onClose} className="absolute top-3 right-3 text-slate-400 hover:text-slate-100">
          <X className="w-4 h-4" />
        </button>
        <div className="font-semibold text-slate-100">Invite team member</div>
        <div className="text-xs text-slate-400 mt-0.5">
          KOGNOS creates the user with a temporary password. Share it out-of-band — the invitee changes it after first login.
        </div>

        {!result ? (
          <div className="mt-4 space-y-3">
            <Field label="Full name" value={name} onChange={setName} placeholder="e.g. Priya Sharma" />
            <Field label="Email" value={email} onChange={setEmail} type="email" placeholder="priya@company.com"
              error={email && !emailValid ? "Enter a valid email address" : undefined} />
            <label className="block">
              <div className="text-xs text-slate-400 mb-1">Role</div>
              <select
                className="input w-full"
                value={role} onChange={(e) => setRole(e.target.value)}
              >
                {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </label>
            {plants.length > 1 && (
              <label className="block">
                <div className="text-xs text-slate-400 mb-1">Plant</div>
                <select
                  className="input w-full"
                  value={plantId ?? ""} onChange={(e) => setPlantId(Number(e.target.value) || undefined)}
                >
                  {plants.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
            )}
            {error && (
              <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/40 flex items-center gap-2 text-rose-300 text-xs">
                <AlertCircle className="w-4 h-4 shrink-0" /><span className="break-words">{error}</span>
              </div>
            )}
            <div className="flex justify-end gap-2 pt-1">
              <button onClick={onClose} className="btn-ghost">Cancel</button>
              <button
                onClick={submit}
                disabled={busy || !name.trim() || !emailValid}
                className="btn-primary disabled:opacity-50"
              >
                {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <UserPlus className="w-4 h-4" />}
                <span className="ml-1">{busy ? "Creating…" : "Create user"}</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-3">
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-sm text-emerald-200">
              Created <span className="font-semibold">{result.user.email}</span> as <span className="font-semibold">{result.user.role}</span>.
            </div>
            <div>
              <div className="text-xs text-slate-400 mb-1">Temporary password (share out-of-band):</div>
              <div className="flex gap-2">
                <input readOnly value={result.temporary_password} className="input w-full font-mono text-xs" />
                <button
                  onClick={async () => {
                    try { await navigator.clipboard.writeText(result.temporary_password); setCopied(true); }
                    catch { /* clipboard blocked */ }
                  }}
                  className="btn-ghost px-3"
                >
                  {copied ? <Check className="w-4 h-4 text-emerald-300" /> : <Copy className="w-4 h-4" />}
                </button>
              </div>
              <div className="text-[11px] text-slate-500 mt-1">{result.note}</div>
            </div>
            <div className="flex justify-end pt-1">
              <button onClick={onInvited} className="btn-primary">Done</button>
            </div>
          </div>
        )}
      </motion.div>
    </div>
  );
}


// ── tiny helpers ────────────────────────────────────────────────────

function Th({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <th className={`text-left px-4 py-2 ${className}`}>{children}</th>;
}
function Td({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <td className={`px-4 py-2 ${className}`}>{children}</td>;
}
function Field({
  label, value, onChange, type = "text", placeholder, error,
}: {
  label: string; value: string; onChange: (v: string) => void;
  type?: string; placeholder?: string; error?: string;
}) {
  return (
    <label className="block">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <input
        className={`input w-full ${error ? "border-rose-400/60" : ""}`}
        type={type} value={value} placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
      />
      {error && <div className="mt-1 text-[11px] text-rose-300">{error}</div>}
    </label>
  );
}
