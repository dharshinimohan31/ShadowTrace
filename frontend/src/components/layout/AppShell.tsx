import { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bot,
  Brain,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Database,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Search,
  Settings,
  ShieldAlert,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const socModules = [
  { to: "/app/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/app/events", label: "Security Events", icon: Database },
  { to: "/app/investigations", label: "Investigations", icon: Search },
  { to: "/app/threat-graph", label: "Threat Intelligence", icon: Network },
  { to: "/app/memory", label: "Memory Evolution", icon: Brain },
  { to: "/app/cases", label: "Cases", icon: Briefcase },
  { to: "/app/reports", label: "Reports", icon: FileText },
  { to: "/app/ai-workspace", label: "AI Workspace", icon: Bot },
  { to: "/app/health", label: "System Health", icon: Activity },
  { to: "/app/settings", label: "Settings", icon: Settings },
];

export function AppShell() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const currentModule =
    socModules.find((m) => location.pathname.startsWith(m.to))?.label ?? "SOC Console";

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen flex bg-[#050509] text-[#F8F5FA]">
      {/* Desktop Left Vertical Neon Navigation Rail */}
      <aside
        aria-label="SOC Module Navigation"
        className={`hidden md:flex flex-col border-r border-[#FF1685]/20 bg-[#0A0A12]/95 transition-all duration-200 ${
          collapsed ? "w-20" : "w-64"
        }`}
      >
        <div className="h-16 px-4 border-b border-white/10 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5 min-w-0">
            <div className="h-9 w-9 shrink-0 rounded-lg border border-[#FF1685]/60 bg-[#FF1685]/15 flex items-center justify-center shadow-[0_0_16px_rgba(255,22,133,0.35)]">
              <ShieldAlert className="h-5 w-5 text-[#FF5EB5]" />
            </div>
            {!collapsed && (
              <span className="font-display text-sm font-extrabold tracking-[0.18em] truncate">
                SHADOW<span className="text-[#FF1685]">TRACE</span>
              </span>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="p-1.5 rounded border border-white/10 text-[#A7A1AE] hover:text-[#FF5EB5] hover:border-[#FF1685]/50 cursor-pointer"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        </div>

        <nav className="flex-1 py-4 px-3 space-y-1.5 overflow-y-auto">
          {socModules.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              title={collapsed ? label : undefined}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-heading font-semibold uppercase tracking-wider transition ${
                  isActive
                    ? "bg-[#FF1685]/18 text-[#FF5EB5] border border-[#FF1685]/50 shadow-[0_0_18px_rgba(255,22,133,0.2)]"
                    : "text-[#A7A1AE] border border-transparent hover:text-[#F8F5FA] hover:bg-white/[0.04]"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-white/10 text-xs text-[#6F6978]">
          {!collapsed && (
            <div className="px-2 py-1 font-heading uppercase tracking-widest">
              Role: <span className="text-[#FF5EB5]">{user?.role ?? "guest"}</span>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-white/10 bg-[#0A0A12]/85 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="md:hidden p-2 rounded border border-white/15 text-[#F8F5FA]"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="text-xs font-heading uppercase tracking-[0.22em] text-[#A7A1AE] truncate">
              <Link to="/" className="hover:text-[#FF5EB5]">
                ShadowTrace
              </Link>{" "}
              <span className="text-[#FF1685] mx-1.5">/</span>
              <span className="text-[#F8F5FA]">{currentModule}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {user && (
              <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg border border-white/10 bg-white/[0.03] text-xs">
                <span className="font-semibold text-[#F8F5FA]">{user.username}</span>
                <span className="px-2 py-0.5 rounded bg-[#FF1685]/20 text-[#FF5EB5] font-heading uppercase tracking-wider text-[10px]">
                  {user.role}
                </span>
              </div>
            )}
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-white/15 text-xs font-heading uppercase tracking-wider text-[#A7A1AE] hover:text-[#FF5EB5] hover:border-[#FF1685]/50 transition cursor-pointer"
            >
              <LogOut className="h-3.5 w-3.5" />
              Logout
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 overflow-y-auto">
          <Outlet />
        </main>
      </div>

      {/* Mobile Navigation Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-black/75"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 bg-[#0A0A12] border-r border-[#FF1685]/40 p-4 flex flex-col">
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <span className="font-display text-sm font-bold tracking-[0.2em]">
                SHADOW<span className="text-[#FF1685]">TRACE</span>
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="p-1 text-[#A7A1AE]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="mt-4 space-y-1.5 flex-1 overflow-y-auto">
              {socModules.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-heading uppercase tracking-wider ${
                      isActive
                        ? "bg-[#FF1685]/20 text-[#FF5EB5] border border-[#FF1685]/50"
                        : "text-[#A7A1AE]"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}
    </div>
  );
}
