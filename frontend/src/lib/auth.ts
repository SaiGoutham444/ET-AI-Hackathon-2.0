/**
 * Tiny auth store — no dependency. Keeps the JWT + tenant context in
 * localStorage so it survives full page reloads, and exposes a React hook
 * via useSyncExternalStore so components re-render on login/logout.
 */
import { useSyncExternalStore } from "react";

const STORAGE_KEY = "kognos.auth.v1";

export type AuthState = {
  accessToken: string | null;
  refreshToken: string | null;
  user: { id: number; uuid: string; name: string; email: string; role: string } | null;
  org: { id: number; uuid: string; name: string; slug: string; industry_id: string } | null;
  plant: { id: number; uuid: string; name: string; location?: string } | null;
};

const initial: AuthState = { accessToken: null, refreshToken: null, user: null, org: null, plant: null };

let state: AuthState = (() => {
  try {
    const raw = typeof window !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
    return raw ? { ...initial, ...JSON.parse(raw) } : initial;
  } catch {
    return initial;
  }
})();

const listeners = new Set<() => void>();
function emit() {
  try {
    if (typeof window !== "undefined") {
      if (state.accessToken) localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      else localStorage.removeItem(STORAGE_KEY);
    }
  } catch { /* ignore quota / private mode */ }
  listeners.forEach((l) => l());
}

export const authStore = {
  get(): AuthState { return state; },

  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },

  setSession(payload: {
    access_token: string; refresh_token?: string;
    user?: AuthState["user"]; org?: AuthState["org"]; plant?: AuthState["plant"];
  }) {
    state = {
      accessToken: payload.access_token,
      refreshToken: payload.refresh_token ?? state.refreshToken,
      user: payload.user ?? state.user,
      org: payload.org ?? state.org,
      plant: payload.plant ?? state.plant,
    };
    emit();
  },

  logout() {
    state = { ...initial };
    emit();
  },

  authHeader(): Record<string, string> {
    return state.accessToken ? { Authorization: `Bearer ${state.accessToken}` } : {};
  },
};

export function useAuth(): AuthState {
  return useSyncExternalStore(authStore.subscribe, authStore.get, authStore.get);
}
