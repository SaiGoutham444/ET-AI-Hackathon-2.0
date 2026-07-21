import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../lib/auth";

/**
 * Route-level auth guard. If no valid token in the store, redirect to /login
 * carrying the attempted location so we can bounce back after sign-in.
 *
 * The default OMEGA REFINERY tenant is public via anonymous fallback on the
 * backend, so unauthenticated /demo* routes still work — RequireAuth is only
 * wrapped around user-specific pages.
 */
export default function RequireAuth() {
  const auth = useAuth();
  const loc = useLocation();
  if (!auth.accessToken) {
    return <Navigate to="/login" replace state={{ from: loc }} />;
  }
  return <Outlet />;
}
