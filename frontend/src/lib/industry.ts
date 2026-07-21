/**
 * Industry-config store — mirrors the `/api/organizations/industry-config`
 * payload for the current tenant. Loads on sign-in, clears on sign-out,
 * caches to sessionStorage so hard refreshes stay fast, and pushes the
 * industry color theme into CSS variables so any component (buttons,
 * charts, badges) can `var(--industry-primary)` without prop drilling.
 */
import { useSyncExternalStore } from "react";
import { authStore } from "./auth";
import { api } from "./api";

const CACHE_KEY = "kognos.industry.v1";

export type EquipmentCategory = {
  id: string; name: string; tag_pattern: string; icon: string;
};
export type KpiDefinition = {
  id: string; name: string; unit: string; target: number;
};
export type ColorTheme = { primary: string; accent: string };

export type IndustryConfig = {
  industry_id: string;
  industry_name: string;
  version: string;
  tagline: string;
  color_theme: ColorTheme;
  icon: string;
  equipment_categories: EquipmentCategory[];
  vocabulary: {
    acronyms: Record<string, string>;
    synonyms: Record<string, string[]>;
    prohibited_cross_terms: string[];
  };
  compliance_framework: { primary_regulator: string; regulations: string[] };
  graph_node_types: string[];
  graph_edge_types: string[];
  kpi_definitions: KpiDefinition[];
  terminology_overrides: Record<string, string>;
  demo_queries: string[];
};

type State = {
  config: IndustryConfig | null;
  loading: boolean;
  error: string | null;
};

const initial: State = { config: null, loading: false, error: null };

let state: State = (() => {
  try {
    const raw = typeof window !== "undefined" ? sessionStorage.getItem(CACHE_KEY) : null;
    if (raw) return { ...initial, config: JSON.parse(raw) as IndustryConfig };
  } catch { /* ignore */ }
  return initial;
})();

const listeners = new Set<() => void>();
function emit() {
  try {
    if (typeof window !== "undefined") {
      if (state.config) sessionStorage.setItem(CACHE_KEY, JSON.stringify(state.config));
      else sessionStorage.removeItem(CACHE_KEY);
    }
  } catch { /* quota / private mode */ }
  applyTheme(state.config);
  listeners.forEach((l) => l());
}

/** Push color_theme into CSS custom properties on <html>. */
function applyTheme(cfg: IndustryConfig | null) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  const primary = cfg?.color_theme?.primary ?? "#0EA5E9";
  const accent = cfg?.color_theme?.accent ?? "#8B5CF6";
  root.style.setProperty("--industry-primary", primary);
  root.style.setProperty("--industry-accent", accent);
  root.style.setProperty("--industry-primary-soft", withAlpha(primary, 0.18));
  root.style.setProperty("--industry-accent-soft", withAlpha(accent, 0.18));
}

function withAlpha(hex: string, alpha: number): string {
  const h = hex.replace("#", "");
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  const r = parseInt(full.slice(0, 2), 16);
  const g = parseInt(full.slice(2, 4), 16);
  const b = parseInt(full.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

async function loadConfig() {
  state = { ...state, loading: true, error: null };
  emit();
  try {
    const cfg = (await api.organizations.industryConfig()) as IndustryConfig;
    state = { config: cfg, loading: false, error: null };
  } catch (e: any) {
    state = { ...state, loading: false, error: String(e?.message ?? e) };
  }
  emit();
}

export const industryStore = {
  get(): State { return state; },
  subscribe(l: () => void) { listeners.add(l); return () => listeners.delete(l); },
  reload: loadConfig,
  clear() {
    state = { ...initial };
    emit();
  },
};

// React on auth changes: load on sign-in, drop on sign-out.
let lastToken: string | null = authStore.get().accessToken;
authStore.subscribe(() => {
  const tok = authStore.get().accessToken;
  if (tok && tok !== lastToken) {
    lastToken = tok;
    loadConfig();
  } else if (!tok && lastToken) {
    lastToken = null;
    industryStore.clear();
  }
});

// Cold-start: warm theme from cache, then verify against server if signed in.
applyTheme(state.config);
if (lastToken) loadConfig();

export function useIndustryConfig(): State {
  return useSyncExternalStore(industryStore.subscribe, industryStore.get, industryStore.get);
}

/**
 * Look up a canonical noun ("Asset", "Incident", "Plant Knowledge Graph")
 * and get its industry-specific label ("Equipment", "Heat", "Refinery
 * Knowledge Graph") when the tenant's config supplies one. Falls back to
 * the canonical noun unchanged.
 */
export function useTerm(canonical: string): string {
  const { config } = useIndustryConfig();
  return config?.terminology_overrides?.[canonical] ?? canonical;
}
