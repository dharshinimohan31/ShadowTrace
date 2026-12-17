import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, LayoutGrid, Lock, Menu, ShieldAlert, X } from "lucide-react";
import { CyberButton } from "../ui/CyberButton";

const navLinks = [
  { label: "Overview", href: "#overview" },
  { label: "Intelligence", href: "#intelligence" },
  { label: "Investigations", href: "#investigations" },
  { label: "Memory", href: "#memory" },
  { label: "Documentation", href: "#architecture" },
];

export function TopNav() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 h-16 border-b border-white/10 bg-[#050509]/88 backdrop-blur-xl">
      <div className="max-w-[1440px] mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-4">
        {/* Left: Grid icon + Diamond emblem + Wordmark */}
        <div className="flex items-center gap-3.5">
          <Link
            to="/app/health"
            aria-label="Open SOC Telemetry Grid"
            className="hidden sm:flex h-9 w-9 rounded border border-white/15 bg-white/5 items-center justify-center text-[#A7A1AE] hover:text-[#FF5EB5] hover:border-[#FF1685]/60 transition"
          >
            <LayoutGrid className="h-4 w-4" />
          </Link>

          <Link to="/" className="flex items-center gap-3 group">
            <div className="relative h-9 w-9 flex items-center justify-center">
              <div className="absolute inset-0 rotate-45 rounded-sm border border-[#FF1685] bg-[#FF1685]/15 shadow-[0_0_16px_rgba(255,22,133,0.45)] group-hover:shadow-[0_0_24px_rgba(255,94,181,0.7)] transition" />
              <ShieldAlert className="relative h-4 w-4 text-[#FF5EB5]" />
            </div>
            <div className="leading-none">
              <span className="font-display text-lg font-extrabold tracking-[0.18em] text-[#F8F5FA]">
                SHADOW<span className="text-[#FF1685]">TRACE</span>
              </span>
              <span className="block text-[9px] font-heading uppercase tracking-[0.34em] text-[#A7A1AE]">
                Cyber Intelligence
              </span>
            </div>
          </Link>
        </div>

        {/* Center Navigation */}
        <nav
          aria-label="Primary Landing Navigation"
          className="hidden lg:flex items-center gap-7"
        >
          {navLinks.map((link) => (
            <a
              key={link.label}
              href={link.href}
              className="text-xs font-heading font-semibold uppercase tracking-[0.2em] text-[#A7A1AE] hover:text-[#FF5EB5] transition relative py-1"
            >
              {link.label}
            </a>
          ))}
        </nav>

        {/* Right Actions */}
        <div className="hidden sm:flex items-center gap-3">
          <CyberButton to="/app/health" variant="outline" size="sm">
            <Lock className="h-3.5 w-3.5 text-[#FF5EB5]" />
            Login
          </CyberButton>
          <CyberButton to="/app/health" variant="primary" size="sm">
            Launch Platform
            <ArrowRight className="h-3.5 w-3.5" />
          </CyberButton>
        </div>

        {/* Mobile menu button */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? "Close menu" : "Open menu"}
          className="lg:hidden p-2 rounded border border-white/15 text-[#F8F5FA] hover:border-[#FF1685]"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Dropdown */}
      {mobileOpen && (
        <div className="lg:hidden border-b border-[#FF1685]/30 bg-[#0A0A12]/98 backdrop-blur-xl px-6 py-4 space-y-3">
          {navLinks.map((link) => (
            <a
              key={link.label}
              href={link.href}
              onClick={() => setMobileOpen(false)}
              className="block py-1.5 text-sm font-heading uppercase tracking-[0.2em] text-[#A7A1AE] hover:text-[#FF5EB5]"
            >
              {link.label}
            </a>
          ))}
          <div className="pt-3 border-t border-white/10 flex flex-wrap gap-3">
            <CyberButton to="/app/health" variant="outline" size="sm">
              Login
            </CyberButton>
            <CyberButton to="/app/health" variant="primary" size="sm">
              Launch Platform
              <ArrowRight className="h-3.5 w-3.5" />
            </CyberButton>
          </div>
        </div>
      )}
    </header>
  );
}
