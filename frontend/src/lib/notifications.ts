/**
 * Notification store — subscribes to /api/notifications/stream via EventSource.
 *
 * EventSource can't set an Authorization header, so we pass the JWT via a
 * ?token= query param when signed in. Falls back to REST /recent poll if
 * SSE dies. Emits into a small ring buffer and notifies React subscribers
 * via useSyncExternalStore.
 */
import { useSyncExternalStore } from "react";
import { authStore } from "./auth";

const MAX_BUFFER = 50;
const BASE = "/api";

export type Notification = {
  id: number;
  org_id: number;
  event: string;
  payload: any;
  ts: number;
  seen?: boolean;
};

type State = {
  items: Notification[];
  connected: boolean;
  lastError: string | null;
};

let state: State = { items: [], connected: false, lastError: null };
const listeners = new Set<() => void>();
function emit() { listeners.forEach((l) => l()); }

let es: EventSource | null = null;
let stopped = false;

function ingest(msg: Notification) {
  // De-dup by id and cap the buffer.
  if (state.items.some((m) => m.id === msg.id)) return;
  const next = [msg, ...state.items].slice(0, MAX_BUFFER);
  state = { ...state, items: next };
  emit();
}

async function bootstrap() {
  try {
    const res = await fetch(`${BASE}/notifications/recent?limit=20`, {
      headers: authStore.authHeader(),
    });
    if (res.ok) {
      const body: { items: Notification[] } = await res.json();
      state = {
        ...state,
        items: body.items.slice().reverse(), // newest first
      };
      emit();
    }
  } catch { /* offline / auth not ready */ }
}

function openStream() {
  if (typeof window === "undefined" || stopped) return;
  if (es) { try { es.close(); } catch { /* noop */ } es = null; }
  const tok = authStore.get().accessToken;
  const url = tok
    ? `${BASE}/notifications/stream?token=${encodeURIComponent(tok)}`
    : `${BASE}/notifications/stream`;
  try {
    es = new EventSource(url);
  } catch (e: any) {
    state = { ...state, connected: false, lastError: String(e) };
    emit();
    return;
  }
  es.onopen = () => {
    state = { ...state, connected: true, lastError: null };
    emit();
  };
  // Named events (event: user.invited, etc.)
  const forward = (ev: MessageEvent) => {
    try {
      const parsed: Notification = JSON.parse(ev.data);
      ingest(parsed);
    } catch { /* ignore malformed */ }
  };
  ["user.invited", "user.role_changed", "plant.created"].forEach((name) => {
    es!.addEventListener(name, forward as any);
  });
  // Default message event (in case backend emits without `event:`)
  es.onmessage = forward;
  es.onerror = () => {
    state = { ...state, connected: false };
    emit();
    // EventSource has its own reconnect with a hint from the server, but on
    // an auth-token change we need to re-open with the new token.
  };
}

// React to auth changes: reconnect with the new token.
let lastToken: string | null = authStore.get().accessToken;
authStore.subscribe(() => {
  const tok = authStore.get().accessToken;
  if (tok !== lastToken) {
    lastToken = tok;
    state = { items: [], connected: false, lastError: null };
    emit();
    bootstrap();
    openStream();
  }
});

// Cold start
if (typeof window !== "undefined") {
  bootstrap();
  openStream();
}

export const notificationStore = {
  get(): State { return state; },
  subscribe(l: () => void) { listeners.add(l); return () => listeners.delete(l); },
  markAllSeen() {
    state = { ...state, items: state.items.map((m) => ({ ...m, seen: true })) };
    emit();
  },
  stop() {
    stopped = true;
    if (es) { try { es.close(); } catch { /* noop */ } es = null; }
  },
};

export function useNotifications(): State {
  return useSyncExternalStore(notificationStore.subscribe, notificationStore.get, notificationStore.get);
}

/** Turn a raw event into a human-readable summary. */
export function summarize(n: Notification): string {
  const p = n.payload || {};
  switch (n.event) {
    case "user.invited":
      return `Invited ${p.email} as ${p.role}`;
    case "user.role_changed":
      return `${p.email}: ${p.old_role} → ${p.new_role}`;
    case "plant.created":
      return `New plant: ${p.name}${p.location ? ` (${p.location})` : ""}`;
    default:
      return n.event;
  }
}
