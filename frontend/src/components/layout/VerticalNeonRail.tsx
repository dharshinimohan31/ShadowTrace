import { Link } from "react-router-dom";
import { Activity, Brain, ChevronDown, Network, Search, Shield } from "lucide-react";

const railItems = [
  { label: "Overview", href: "#overview", icon: Shield },
  { label: "Intelligence", href: "#intelligence", icon: Search },
  { label: "Memory", href: "#memory", icon: Brain },
  { label: "Architecture", href: "#architecture", icon: Network },
];

export function VerticalNeonRail() {
  return (
    <aside
      aria-label="Vertical telemetry rail"
      className="hidden xl:flex flex-col items-center justify-between w-14 py-6 px-2 rounded-2xl border border-[#FF1685]/25 bg-[#0A0A12]/80 backdrop-blur-md shadow-[0_0_24px_rgba(255,22,133,0.12)]"
    >
      <div className="flex flex-col items-center gap-3">
        {railItems.map(({ label, href, icon: Icon }) => (
          <a
            key={label}
            href={href}
            title={label}
            aria-label={label}
            className="h-9 w-9 rounded-lg border border-white/10 bg-white/[0.03] flex items-center justify-center text-[#A7A1AE] hover:text-[#FF5EB5] hover:border-[#FF1685]/60 hover:shadow-[0_0_14px_rgba(255,22,133,0.35)] transition"
          >
            <Icon className="h-4 w-4" />
          </a>
        ))}
        <Link
          to="/app/health"
          title="System Health"
          aria-label="System Health"
          className="h-9 w-9 rounded-lg border border-[#FF1685]/40 bg-[#FF1685]/15 flex items-center justify-center text-[#FF5EB5] hover:bg-[#FF1685]/30 transition"
        >
          <Activity className="h-4 w-4" />
        </Link>
      </div>

      <div className="my-6 flex items-center justify-center">
        <span
          className="text-[10px] font-heading uppercase tracking-[0.34em] text-[#6F6978]"
          style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}
        >
          SOC TELEMETRY
        </span>
      </div>

      <a
        href="#intelligence"
        aria-label="Scroll to intelligence modules"
        className="flex flex-col items-center gap-1 text-[9px] font-heading uppercase tracking-[0.25em] text-[#FF5EB5] hover:text-white transition"
      >
        <span>Scroll</span>
        <ChevronDown className="h-3.5 w-3.5 animate-bounce" />
      </a>
    </aside>
  );
}
