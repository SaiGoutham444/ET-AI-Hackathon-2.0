import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Brain,
  Upload,
  Share2,
  Wrench,
  ShieldCheck,
  AlertTriangle,
  Boxes,
  Clock,
  Crown,
  Zap,
  BookOpenCheck,
  Workflow,
  LogIn,
  LogOut,
  ShieldAlert,
  GitMerge,
  Container,
  Thermometer,
  Wind,
  Database,
  Atom,
  Factory,
  Cog,
  Cpu,
  Flame,
  Pill,
  Fuel,
  Building2,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { cn } from "../lib/utils";
import { authStore, useAuth } from "../lib/auth";
import { useIndustryConfig } from "../lib/industry";
import NotificationBell from "./NotificationBell";

const CORE_NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/plantgpt", label: "PlantGPT", icon: Brain },
  { to: "/upload", label: "Upload Center", icon: Upload },
  { to: "/graph", label: "Knowledge Graph", icon: Share2 },
  { to: "/maintenance", label: "Maintenance", icon: Wrench },
  { to: "/compliance", label: "Compliance", icon: ShieldCheck },
  { to: "/incidents", label: "Incident Analyzer", icon: AlertTriangle },
  { to: "/twin", label: "Digital Twin", icon: Boxes },
  { to: "/timeline", label: "Timeline Explorer", icon: Clock },
  { to: "/simulator", label: "Failure Simulator", icon: Zap },
  { to: "/lessons", label: "Lessons Learned", icon: BookOpenCheck },
  { to: "/workflows", label: "Agentic Workflows", icon: Workflow },
  { to: "/executive", label: "Executive View", icon: Crown },
];

// Icons that industry-config equipment_categories may reference by string.
// Fallback to Cog for anything unmapped.
const ICON_MAP: Record<string, LucideIcon> = {
  GitMerge, Container, Thermometer, Wind, Database, Atom,
  Factory, Cog, Cpu, Flame, Pill, Fuel, Building2, Boxes,
};

export default function Sidebar() {
  const auth = useAuth();
  const { config } = useIndustryConfig();
  const isAdmin = auth.user?.role === "org_admin" || auth.user?.role === "platform_admin";
  const orgName = auth.org?.name || "OMEGA REFINERY";
  const plantName = auth.plant?.name;
  const initials = (auth.org?.name || "IB")
    .split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase().slice(0, 2) || "IB";
  const equipmentCategories = config?.equipment_categories ?? [];
  const industryLabel = config?.industry_name ?? "Public demo";

  return (
    <aside className="hidden lg:flex w-64 shrink-0 flex-col gap-2 p-4 border-r border-white/5 bg-ink-900/60 backdrop-blur-xl">
      <div className="flex items-center gap-2 px-2 py-3">
        <NavLink to="/" className="flex items-center gap-3 min-w-0 flex-1">
          <div
            className="h-9 w-9 rounded-xl grid place-items-center text-ink-950 font-extrabold shrink-0"
            style={{
              backgroundImage:
                "linear-gradient(135deg, var(--industry-primary, #0EA5E9), var(--industry-accent, #8B5CF6))",
            }}
          >
            {initials}
          </div>
          <div className="min-w-0">
            <div className="font-bold tracking-tight text-slate-100 truncate">{orgName}</div>
            <div className="text-[11px] text-slate-400 truncate">
              {plantName ? `${plantName} · ${industryLabel}` : industryLabel}
            </div>
          </div>
        </NavLink>
        <NotificationBell />
      </div>

      <nav className="mt-2 flex flex-col gap-1 overflow-y-auto pr-1">
        {CORE_NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-3 py-2 rounded-xl text-sm transition-all",
                isActive
                  ? "text-slate-100 ring-1"
                  : "text-slate-300 hover:bg-white/5"
              )
            }
            style={({ isActive }: any) =>
              isActive
                ? {
                    backgroundImage:
                      "linear-gradient(90deg, var(--industry-primary-soft, rgba(14,165,233,0.14)), var(--industry-accent-soft, rgba(139,92,246,0.14)))",
                    boxShadow: "inset 0 0 0 1px var(--industry-primary-soft, rgba(14,165,233,0.28))",
                  }
                : undefined
            }
          >
            <Icon className="w-4 h-4" />
            <span>{label}</span>
          </NavLink>
        ))}

        {isAdmin && (
          <NavLink
            to="/admin"
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-3 py-2 rounded-xl text-sm transition-all mt-2",
                isActive
                  ? "text-slate-100 ring-1"
                  : "text-slate-300 hover:bg-white/5"
              )
            }
            style={({ isActive }: any) =>
              isActive
                ? {
                    backgroundImage:
                      "linear-gradient(90deg, var(--industry-primary-soft, rgba(14,165,233,0.14)), var(--industry-accent-soft, rgba(139,92,246,0.14)))",
                    boxShadow: "inset 0 0 0 1px var(--industry-primary-soft, rgba(14,165,233,0.28))",
                  }
                : undefined
            }
          >
            <ShieldAlert className="w-4 h-4" />
            <span>Admin Console</span>
          </NavLink>
        )}

        {equipmentCategories.length > 0 && (
          <div className="mt-4">
            <div className="px-3 pb-1 text-[10px] uppercase tracking-widest text-slate-500">
              Equipment
            </div>
            {equipmentCategories.map((cat) => {
              const Icon = ICON_MAP[cat.icon] || Cog;
              return (
                <NavLink
                  key={cat.id}
                  to={`/twin?category=${encodeURIComponent(cat.id)}`}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 px-3 py-1.5 rounded-lg text-[13px] transition-all",
                      isActive
                        ? "text-slate-100 bg-white/5"
                        : "text-slate-400 hover:text-slate-200 hover:bg-white/5"
                    )
                  }
                >
                  <span
                    className="w-6 h-6 rounded-md grid place-items-center"
                    style={{
                      backgroundColor: "var(--industry-primary-soft, rgba(14,165,233,0.18))",
                      color: "var(--industry-primary, #0EA5E9)",
                    }}
                  >
                    <Icon className="w-3.5 h-3.5" />
                  </span>
                  <span className="truncate">{cat.name}</span>
                </NavLink>
              );
            })}
          </div>
        )}
      </nav>

      <div className="mt-auto flex flex-col gap-2">
        {auth.accessToken ? (
          <div className="p-3 rounded-xl glass">
            <div className="label-xs">Signed in as</div>
            <div className="text-sm text-slate-200 mt-1 truncate">{auth.user?.name || auth.user?.email}</div>
            <div className="text-[11px] text-slate-400 truncate">{auth.user?.role} · {auth.user?.email}</div>
            <button
              onClick={() => authStore.logout()}
              className="mt-2 w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-xs text-slate-300 hover:bg-white/5"
            >
              <LogOut className="w-3.5 h-3.5" /> Sign out
            </button>
          </div>
        ) : (
          <NavLink to="/login" className="p-3 rounded-xl glass block hover:bg-white/5">
            <div className="label-xs">Anonymous</div>
            <div className="text-xs text-slate-400 mt-1">Viewing public demo tenant.</div>
            <div className="mt-2 flex items-center gap-2 text-xs text-cyan-300">
              <LogIn className="w-3.5 h-3.5" /> Sign in
            </div>
          </NavLink>
        )}
        <div className="p-3 rounded-xl glass">
          <div className="label-xs">System</div>
          <div className="text-sm text-emerald-300 mt-1">All agents online</div>
          <div className="text-[11px] text-slate-400 mt-1">GraphRAG • ChromaDB • NetworkX</div>
        </div>
      </div>
    </aside>
  );
}
