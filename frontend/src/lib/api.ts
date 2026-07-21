import { authStore } from "./auth";

const BASE = "/api";

/**
 * Fetch a binary/text export with the current auth header and trigger a
 * browser download. Uses a same-origin object URL so it works even when the
 * export endpoint is streamed (no full-buffer round-trip through JSON).
 */
async function _download(url: string, suggestedName: string): Promise<void> {
  const res = await fetch(url, { headers: authStore.authHeader() });
  if (res.status === 401) { authStore.logout(); throw new Error("Not signed in"); }
  if (!res.ok) throw new Error(`Download failed: ${res.status}`);
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = objectUrl;
  a.download = suggestedName;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  // Free the blob after the click has been dispatched.
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}

async function http<T = any>(path: string, init?: RequestInit): Promise<T> {
  const auth = authStore.authHeader();
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...auth, ...(init?.headers || {}) },
    ...init,
  });
  if (res.status === 401) {
    // Token expired or invalid — clear session so the UI re-prompts
    authStore.logout();
  }
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status} ${path}: ${text}`);
  }
  return res.json();
}

export const api = {
  health: () => http("/health"),
  dashboard: () => http("/dashboard/kpis"),

  documents: {
    list: () => http("/documents"),
    upload: async (file: File, doc_type: string) => {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_type", doc_type);
      const res = await fetch(`${BASE}/documents/upload`, {
        method: "POST", body: fd, headers: authStore.authHeader(),
      });
      if (!res.ok) throw new Error(await res.text());
      return res.json();
    },
    uploadStream: async (file: File, doc_type: string, onEvent: (e: any) => void) => {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_type", doc_type);
      const res = await fetch(`${BASE}/documents/upload-stream`, {
        method: "POST", body: fd, headers: authStore.authHeader(),
      });
      if (!res.ok || !res.body) throw new Error(await res.text());
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let lineEnd: number;
        while ((lineEnd = buf.indexOf("\n\n")) !== -1) {
          const line = buf.slice(0, lineEnd);
          buf = buf.slice(lineEnd + 2);
          if (line.startsWith("data: ")) {
            try { onEvent(JSON.parse(line.slice(6))); } catch (_e) { /* malformed line */ }
          }
        }
      }
    },
    chunks: (docId: number) => http(`/documents/${docId}/chunks`),
    downloadUrl: (docId: number) => `${BASE}/documents/${docId}/download`,
    findByName: async (filename: string) => {
      const docs: any[] = await http("/documents");
      return docs.find((d) => d.filename === filename);
    },
  },

  plantGpt: {
    ask: (query: string, top_k = 5) =>
      http("/plantgpt/ask", { method: "POST", body: JSON.stringify({ query, top_k }) }),
    suggestions: () => http("/plantgpt/suggestions"),
  },

  graph: {
    all: () => http("/graph/all"),
    neighbors: (id: string, depth = 2) => http(`/graph/neighbors/${encodeURIComponent(id)}?depth=${depth}`),
    stats: () => http("/graph/stats"),
  },

  assets: {
    list: () => http("/assets"),
    get: (tag: string) => http(`/assets/${tag}`),
  },

  maintenance: {
    fleet: () => http("/maintenance/fleet"),
    asset: (tag: string) => http(`/maintenance/asset/${tag}`),
  },

  compliance: {
    all: () => http("/compliance/all"),
    body: (body: string) => http(`/compliance/${body}`),
    car: (regulation_code: string) =>
      http(`/compliance/car/${encodeURIComponent(regulation_code)}`, { method: "POST" }),
  },

  incidents: {
    list: () => http("/incidents"),
    get: (id: string) => http(`/incidents/${id}`),
    rca: (payload: any) => http("/incidents/rca", { method: "POST", body: JSON.stringify(payload) }),
  },

  twin: {
    layout: () => http("/twin/layout"),
    asset: (tag: string) => http(`/twin/asset/${tag}`),
  },

  timeline: {
    byAsset: (tag: string) => http(`/timeline/${tag}`),
    all: () => http("/timeline"),
  },

  simulator: {
    run: (asset_tag: string) =>
      http("/simulator/run", { method: "POST", body: JSON.stringify({ asset_tag }) }),
  },

  lessons: {
    patterns: () => http("/lessons/patterns"),
    articles: () => http("/lessons/articles"),
    capture: (payload: any) => http("/lessons/capture", { method: "POST", body: JSON.stringify(payload) }),
  },

  sops: {
    list: () => http("/sops"),
    get: (id: string) => http(`/sops/${id}`),
  },

  workflows: {
    catalog: () => http("/workflows/catalog"),
    incident: (incident_id: string) =>
      http("/workflows/incident-investigation", { method: "POST", body: JSON.stringify({ incident_id }) }),
    asset: (asset_tag: string) =>
      http("/workflows/asset-deep-dive", { method: "POST", body: JSON.stringify({ asset_tag }) }),
    compliance: (body: string) =>
      http("/workflows/compliance-audit-package", { method: "POST", body: JSON.stringify({ body }) }),
  },

  capabilities: () => http("/documents/capabilities"),

  auth: {
    login: (email: string, password: string) =>
      http("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
    refresh: (refresh_token: string) =>
      http("/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token }) }),
    me: () => http("/auth/me"),
  },

  organizations: {
    industries: () => http<IndustryOption[]>("/organizations/industries"),
    register: (payload: RegisterPayload) =>
      http("/organizations/register", { method: "POST", body: JSON.stringify(payload) }),
    me: () => http("/organizations/me"),
    industryConfig: () => http("/organizations/industry-config"),
  },

  exports: {
    // Return absolute URLs so we can use them in <a download> or window.open.
    // Tokens go via a synthetic form-post trampoline elsewhere; for now the
    // download buttons rely on the browser session being anonymous (public
    // demo tenant) unless we later add a fetch-and-save flow.
    csvUrl: (kind: "assets"|"incidents"|"compliance"|"work-orders"|"sops"|"audit-log") =>
      `${BASE}/exports/${kind}.csv`,
    carPdfUrl: (regulationCode: string) =>
      `${BASE}/exports/car/${encodeURIComponent(regulationCode)}.pdf`,
    // Preferred: fetch with auth header, then trigger a client-side download
    // so tenant-scoped exports work for signed-in users.
    downloadCsv: async (kind: "assets"|"incidents"|"compliance"|"work-orders"|"sops"|"audit-log") =>
      _download(`${BASE}/exports/${kind}.csv`, `kognos-${kind}.csv`),
    downloadCarPdf: async (regulationCode: string) =>
      _download(
        `${BASE}/exports/car/${encodeURIComponent(regulationCode)}.pdf`,
        `CAR-${regulationCode}.pdf`,
      ),
  },

  admin: {
    users: () => http<AdminUser[]>("/organizations/admin/users"),
    invite: (payload: InvitePayload) =>
      http<InviteResponse>("/organizations/admin/users/invite", {
        method: "POST", body: JSON.stringify(payload),
      }),
    changeRole: (userId: number, role: string) =>
      http(`/organizations/admin/users/${userId}/role`, {
        method: "POST", body: JSON.stringify({ role }),
      }),
    deactivate: (userId: number) =>
      http(`/organizations/admin/users/${userId}/deactivate`, { method: "POST" }),
    plants: () => http<AdminPlant[]>("/organizations/admin/plants"),
    addPlant: (payload: AddPlantPayload, seedStarterPack = false) =>
      http(
        `/organizations/admin/plants?seed_starter_pack=${seedStarterPack ? "true" : "false"}`,
        { method: "POST", body: JSON.stringify(payload) },
      ),
    auditLog: (limit = 50) => http<AuditEntry[]>(`/organizations/admin/audit-log?limit=${limit}`),
  },
};

export type AdminUser = {
  id: number; uuid: string; name: string; email: string; role: string;
  is_active: boolean; plant_id: number | null;
  last_login: string | null; created_at: string;
};
export type AdminPlant = {
  id: number; uuid: string; name: string;
  location_city: string; location_state: string;
  employee_count: number; is_active: boolean;
};
export type InvitePayload = {
  name: string; email: string; role: string;
  plant_id?: number; temporary_password?: string;
};
export type InviteResponse = {
  user: AdminUser;
  temporary_password: string;
  note: string;
};
export type AddPlantPayload = {
  name: string; location_city?: string; location_state?: string;
  location_country?: string; employee_count?: number;
};
export type AuditEntry = {
  id: number; user_id: number | null; action: string;
  resource_type: string | null; resource_id: string | null;
  success: boolean; meta: any; at: string | null;
};

export type IndustryOption = {
  id: string;
  name: string;
  tagline: string;
  icon: string;
  color_theme: { primary: string; accent: string };
  version: string;
};

export type RegisterPayload = {
  org_name: string;
  industry_id: string;
  contact_name: string;
  contact_email: string;
  plant_name: string;
  plant_location_city?: string;
  plant_location_state?: string;
  admin_password: string;
  employee_count?: number;
};

export type AskResponse = {
  query: string;
  answer: string;
  confidence: number;
  sources: { name: string; type: string; score: number }[];
  retrieved_chunks: { text: string; source: string; score: number }[];
  graph_evidence: { nodes: any[]; edges: any[] };
  related_assets: string[];
  latency_ms: number;
};
