import { NavLink, Outlet } from "react-router-dom";
import { Activity, ShieldAlert, Home } from "lucide-react";

const navItems = [
  { to: "/", label: "Landing", icon: Home },
  { to: "/app/health", label: "System Health", icon: Activity },
];

export function AppShell() {
  return (
    <div className="min-h-screen flex flex-col bg-[#050509] text-[#F8F5FA]">
      <header className="h-16 border-b border-pink-500/20 bg-[#0A0A12]/90 backdrop-blur-md px-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg border border-pink-500/50 bg-pink-500/10 flex items-center justify-center shadow-[0_0_16px_rgba(255,22,133,0.3)]">
            <ShieldAlert className="h-5 w-5 text-[#FF1685]" />
          </div>
          <span className="font-display tracking-[0.2em] text-lg font-bold">
            SHADOW<span className="text-[#FF1685]">TRACE</span>
          </span>
        </div>
        <nav className="flex items-center gap-4">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-1.5 rounded text-sm font-heading tracking-wider uppercase transition ${
                  isActive
                    ? "bg-[#FF1685]/20 text-[#FF5EB5] border border-[#FF1685]/50"
                    : "text-[#A7A1AE] hover:text-[#F8F5FA]"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="flex-1 p-6">
        <Outlet />
      </main>
    </div>
  );
}
