import { type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { PageSpinner } from "@/components/common/PageSpinner";
import { useAuth } from "@/hooks/useAuth";

interface ProtectedRouteProps {
  children: ReactNode;
  requireAdmin?: boolean;
}

/** Gate a route behind authentication (and optionally the admin role). */
export function ProtectedRoute({ children, requireAdmin = false }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  if (isLoading) return <PageSpinner />;

  if (!isAuthenticated) {
    return <Navigate to="/auth" state={{ from: location.pathname }} replace />;
  }
  if (requireAdmin && user?.role !== "admin") {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}
