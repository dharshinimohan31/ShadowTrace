import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import type { UserRole } from "../../types/auth";

export function ProtectedRoute({
  children,
  requiredRole,
}: {
  children: ReactNode;
  requiredRole?: UserRole;
}) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#050509] text-[#A7A1AE] flex items-center justify-center font-heading uppercase tracking-widest text-sm">
        Verifying SOC session...
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (requiredRole && user.role !== requiredRole) {
    return (
      <div className="st-panel rounded-xl p-8 max-w-xl mx-auto mt-12 text-center space-y-3 border-rose-500/40">
        <ShieldAlert className="h-8 w-8 text-[#FF1685] mx-auto" />
        <h2 className="font-display text-xl font-bold uppercase">
          Access Restricted
        </h2>
        <p className="text-sm text-[#A7A1AE]">
          Your current role (<span className="text-[#F8F5FA]">{user.role}</span>) does not
          have permission to access this view. Required role:{" "}
          <span className="text-[#FF5EB5]">{requiredRole}</span>.
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
