import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { ThreatGlobeCanvas } from "../3d/ThreatGlobeCanvas";

export function FeatureDock() {
  return (
    <div id="investigations" className="mt-6">
      <div className="st-panel-beveled p-4 sm:p-5">
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-white/10">
          {/* Column 1: Security Monitoring + 3D Globe */}
          <div className="flex items-center gap-4 py-3 md:py-1 md:pr-5">
            <div className="shrink-0">
              <ThreatGlobeCanvas />
            </div>
            <div>
              <div className="text-[10px] font-heading uppercase tracking-[0.26em] text-[#A7A1AE]">
                Security Monitoring
              </div>
              <div className="font-condensed text-4xl font-extrabold tracking-tight text-[#FF1685] leading-none mt-1">
                24/7
              </div>
              <div className="text-[10px] font-heading uppercase tracking-[0.22em] text-[#6F6978] mt-1">
                Identity &amp; Auth Telemetry
              </div>
            </div>
          </div>

          {/* Column 2: Cyber AI + 3D Shield */}
          <div className="flex items-center gap-4 py-3 md:py-1 md:px-5">
            <div className="h-20 w-20 shrink-0 rounded-lg overflow-hidden bg-[#050509] flex items-center justify-center">
              <img
                src="/assets/cyber-shield-3d.jpg"
                alt="3D Cyber AI Shield"
                loading="lazy"
                className="h-20 w-20 object-contain mix-blend-screen scale-110"
              />
            </div>
            <div>
              <div className="text-[10px] font-heading uppercase tracking-[0.26em] text-[#A7A1AE]">
                Hybrid Engine
              </div>
              <div className="font-condensed text-3xl font-extrabold uppercase tracking-wide text-[#FF1685] leading-none mt-1">
                CYBER AI
              </div>
              <div className="text-[10px] font-heading uppercase tracking-[0.2em] text-[#6F6978] mt-1">
                Evidence-Backed Reasoning
              </div>
            </div>
          </div>

          {/* Column 3: Persistent Memory + 3D Neural Core */}
          <div className="flex items-center gap-4 py-3 md:py-1 md:px-5">
            <div className="h-20 w-20 shrink-0 rounded-lg overflow-hidden bg-[#050509] flex items-center justify-center">
              <img
                src="/assets/memory-core-3d.jpg"
                alt="3D Hindsight Memory Core"
                loading="lazy"
                className="h-20 w-20 object-contain mix-blend-screen scale-110"
              />
            </div>
            <div>
              <div className="text-[10px] font-heading uppercase tracking-[0.26em] text-[#A7A1AE]">
                Persistent Memory
              </div>
              <div className="font-condensed text-2xl font-extrabold uppercase tracking-wide text-[#F8F5FA] leading-none mt-1">
                HINDSIGHT
              </div>
              <div className="text-[10px] font-heading uppercase tracking-[0.2em] text-[#FF5EB5] mt-1">
                Retain • Recall • Reflect
              </div>
            </div>
          </div>

          {/* Column 4: Threat Intelligence Radial Launch Dial */}
          <div className="flex items-center justify-between gap-4 py-3 md:py-1 md:pl-5">
            <div>
              <div className="text-[10px] font-heading uppercase tracking-[0.26em] text-[#A7A1AE]">
                Threat Intelligence
              </div>
              <div className="font-heading text-base font-bold uppercase tracking-wider text-[#F8F5FA] mt-1">
                Cross-Incident Graph
              </div>
              <div className="text-[11px] text-[#A7A1AE] mt-0.5">
                Inspect live subsystem telemetry
              </div>
            </div>

            <Link
              to="/app/health"
              aria-label="Open ShadowTrace Platform"
              className="group relative h-20 w-20 shrink-0 flex items-center justify-center"
            >
              <span className="absolute inset-0 rounded-full border border-[#FF1685]/40 group-hover:scale-105 transition" />
              <span className="absolute inset-2 rounded-full border border-dashed border-[#FF5EB5]/50 group-hover:rotate-45 transition duration-500" />
              <span className="absolute inset-4 rounded-full border border-[#8A43FF]/60 bg-[#FF1685]/15 group-hover:bg-[#FF1685]/35 transition" />
              <ArrowRight className="relative h-5 w-5 text-[#FF5EB5] group-hover:translate-x-0.5 transition" />
            </Link>
          </div>
        </div>
      </div>

      {/* Micro-ticker strip matching reference bottom bar */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 px-2 text-[10px] font-heading uppercase tracking-[0.26em] text-[#6F6978]">
        <div className="flex flex-wrap items-center gap-6">
          <span>SECURITY MONITORING</span>
          <span>CYBER AI</span>
          <span>PERSISTENT MEMORY</span>
          <span>THREAT INTELLIGENCE</span>
        </div>
        <span className="px-3 py-1 rounded-full bg-[#FF1685] text-[#F8F5FA] font-bold tracking-[0.2em] shadow-[0_0_16px_rgba(255,22,133,0.45)]">
          SHADOWTRACE • EVERY INVESTIGATION MAKES US SMARTER
        </span>
      </div>
    </div>
  );
}
