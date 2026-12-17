import { ArrowRight, Brain, Cpu, ShieldCheck } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { TopNav } from "../components/layout/TopNav";
import { VerticalNeonRail } from "../components/layout/VerticalNeonRail";
import { CyberButton } from "../components/ui/CyberButton";
import { StatusBadge } from "../components/ui/StatusBadge";
import { FeatureDock } from "../components/landing/FeatureDock";
import { IntelligenceSections } from "../components/landing/IntelligenceSections";
import { useHealthQuery } from "../api/health";
import type { ProbeStatus } from "../types/health";

export function LandingPage() {
  const shouldReduceMotion = useReducedMotion();
  const { data: health, isLoading, isError } = useHealthQuery();

  const backendStatus: ProbeStatus = isError
    ? "unavailable"
    : isLoading
      ? "unconfigured"
      : (health?.subsystems.backend?.status ?? "unconfigured");

  const dbStatus: ProbeStatus = isError
    ? "unavailable"
    : isLoading
      ? "unconfigured"
      : (health?.subsystems.postgresql?.status ?? "unconfigured");

  const memoryStatus: ProbeStatus = isError
    ? "unavailable"
    : isLoading
      ? "unconfigured"
      : (health?.subsystems.hindsight?.status ?? "unconfigured");

  const statusCards = [
    {
      title: "Intelligence Engine",
      subtitle: isLoading
        ? "Checking backend probe..."
        : isError
          ? "Backend offline"
          : `FastAPI + PostgreSQL (${dbStatus})`,
      status: backendStatus,
      icon: Cpu,
    },
    {
      title: "Hindsight Memory",
      subtitle: isLoading
        ? "Checking memory service..."
        : health?.subsystems.hindsight?.detail ?? "Local embed service",
      status: memoryStatus,
      icon: Brain,
    },
    {
      title: "Detection Scope",
      subtitle: "Identity • Auth • Impossible Travel",
      status: "healthy" as ProbeStatus,
      badgeLabel: "Active Rules",
      icon: ShieldCheck,
    },
  ];

  return (
    <div id="overview" className="min-h-screen bg-[#050509] text-[#F8F5FA] relative">
      {/* Ambient crimson/magenta stage lighting */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 overflow-hidden"
      >
        <div className="absolute -top-24 left-1/2 -translate-x-1/2 w-[920px] h-[540px] rounded-full bg-[#FF1685]/14 blur-[150px]" />
        <div className="absolute top-[28%] right-[-10%] w-[520px] h-[520px] rounded-full bg-[#8A43FF]/10 blur-[150px]" />
        <div className="absolute inset-0 st-grid-bg opacity-65" />
        <div className="absolute inset-0 st-scanline-overlay" />
      </div>

      <TopNav />

      {/* Main Cinematic Hero Container */}
      <main className="relative z-10 max-w-[1440px] mx-auto px-4 sm:px-8 pt-6 pb-8">
        <div className="flex gap-6 items-stretch">
          <VerticalNeonRail />

          <div className="flex-1 min-w-0">
            {/* Hero Stage */}
            <div className="relative rounded-2xl border border-white/10 bg-[#07070D]/80 overflow-hidden px-5 sm:px-10 pt-6 pb-8">
              {/* Top Hero Micro-Header */}
              <div className="flex items-center justify-between text-[11px] font-heading uppercase tracking-[0.28em] text-[#A7A1AE] relative z-20">
                <span className="flex items-center gap-2">
                  <span className="text-[#FF1685]">//</span> Autonomous SOC Investigation
                </span>
                <div className="flex items-center gap-4">
                  <span className="hidden sm:inline">HYBRID CYBER AI</span>
                  <span className="px-2 py-0.5 rounded border border-[#FF1685]/40 text-[#FF5EB5] font-display">
                    01
                  </span>
                </div>
              </div>

              {/* Oversized Background Display Typography (Reference Signature) */}
              <div
                aria-hidden="true"
                className="pointer-events-none select-none absolute inset-x-0 top-10 sm:top-8 flex justify-center overflow-hidden z-0"
              >
                <span className="font-condensed font-extrabold uppercase tracking-[-0.03em] text-[17vw] sm:text-[138px] lg:text-[176px] leading-[0.84] text-transparent bg-clip-text bg-gradient-to-b from-[#FF1685]/35 via-[#9E0B48]/30 to-transparent whitespace-nowrap">
                  SHADOWTRACE
                </span>
              </div>

              {/* Subtle Radar HUD Reticle behind right shoulder */}
              <div
                aria-hidden="true"
                className="pointer-events-none hidden md:block absolute right-[23%] top-20 w-72 h-72 rounded-full border border-[#FF1685]/18 z-0"
              >
                <div className="absolute inset-6 rounded-full border border-dashed border-[#FF5EB5]/20" />
                <div className="absolute inset-14 rounded-full border border-[#8A43FF]/25" />
              </div>

              {/* Asymmetric 3-Column Hero Composition */}
              <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center mt-6 lg:mt-4">
                {/* Left Column */}
                <motion.div
                  initial={shouldReduceMotion ? false : { opacity: 0, y: 18 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.45 }}
                  className="lg:col-span-4 space-y-5 pt-4 lg:pt-14"
                >
                  <h1 className="font-condensed text-5xl sm:text-6xl font-extrabold uppercase leading-[0.92] tracking-tight">
                    <span className="block text-[#F8F5FA]">EVERY THREAT.</span>
                    <span className="block text-[#FF1685] drop-shadow-[0_0_24px_rgba(255,22,133,0.4)]">
                      LEAVES A TRACE.
                    </span>
                  </h1>

                  <p className="text-sm sm:text-base text-[#A7A1AE] leading-relaxed max-w-md">
                    An intelligent cybersecurity platform that remembers incidents, connects
                    suspicious activity and learns from every investigation.
                  </p>

                  <div className="flex flex-wrap items-center gap-3 pt-2">
                    <CyberButton to="/app/investigations" variant="primary" size="md">
                      Launch Investigation
                      <ArrowRight className="h-4 w-4" />
                    </CyberButton>
                    <a
                      href="#intelligence"
                      className="st-outline-btn inline-flex items-center gap-2 px-5 py-2.5 rounded-md font-heading font-bold uppercase tracking-[0.14em] text-sm"
                    >
                      Explore Intelligence
                    </a>
                  </div>
                </motion.div>

                {/* Center Column: 3D Cyber Guardian */}
                <motion.div
                  initial={shouldReduceMotion ? false : { opacity: 0, scale: 0.96 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.55 }}
                  className="lg:col-span-4 flex justify-center relative"
                >
                  <div className="relative w-full max-w-[390px] aspect-square flex items-end justify-center">
                    {/* Ambient radial magenta halo */}
                    <div className="absolute inset-6 rounded-full bg-radial from-[#FF1685]/35 via-[#9E0B48]/15 to-transparent blur-2xl" />

                    {/* Cyber Guardian Render */}
                    <img
                      src="/assets/cyber-guardian.jpg"
                      alt="ShadowTrace Cyber Guardian"
                      className="relative z-10 w-full h-full object-contain mix-blend-screen drop-shadow-[0_0_32px_rgba(255,22,133,0.28)]"
                    />

                    {/* Subtle animated holographic scan beam */}
                    <div
                      aria-hidden="true"
                      className="st-scan-beam pointer-events-none absolute inset-x-8 top-0 h-10 bg-gradient-to-b from-transparent via-[#FF5EB5]/25 to-transparent z-20"
                    />
                  </div>
                </motion.div>

                {/* Right Column: Live Engine & Memory Indicators */}
                <motion.div
                  initial={shouldReduceMotion ? false : { opacity: 0, x: 16 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.5 }}
                  className="lg:col-span-4 space-y-4 lg:pl-4"
                >
                  <div>
                    <h2 className="font-condensed text-3xl sm:text-4xl font-extrabold uppercase tracking-wide">
                      <span className="text-[#F8F5FA]">CYBER </span>
                      <span className="text-[#FF1685]">INTELLIGENCE</span>
                    </h2>
                    <p className="mt-1.5 text-xs sm:text-sm text-[#A7A1AE] leading-relaxed">
                      Combining deterministic identity rules, cross-incident graph correlation,
                      and Hindsight persistent memory.
                    </p>
                  </div>

                  <CyberButton to="/app/health" variant="outline" size="sm">
                    View System Health
                    <ArrowRight className="h-3.5 w-3.5 text-[#FF5EB5]" />
                  </CyberButton>

                  <div className="space-y-2.5 pt-1">
                    {statusCards.map(({ title, subtitle, status, badgeLabel, icon: Icon }) => (
                      <div
                        key={title}
                        className="rounded-xl border border-[#FF1685]/25 bg-[#0D0D16]/90 px-4 py-3 flex items-center justify-between gap-3 hover:border-[#FF1685]/55 transition"
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="h-9 w-9 shrink-0 rounded-lg border border-[#FF1685]/40 bg-[#FF1685]/12 flex items-center justify-center text-[#FF5EB5]">
                            <Icon className="h-4 w-4" />
                          </div>
                          <div className="min-w-0">
                            <div className="text-xs font-heading font-bold uppercase tracking-wider text-[#F8F5FA]">
                              {title}
                            </div>
                            <div className="text-[11px] text-[#A7A1AE] truncate">
                              {subtitle}
                            </div>
                          </div>
                        </div>
                        <StatusBadge status={status} label={badgeLabel} />
                      </div>
                    ))}
                  </div>
                </motion.div>
              </div>
            </div>

            {/* Bottom Beveled Holographic Feature Dock */}
            <FeatureDock />
          </div>
        </div>
      </main>

      {/* Product Explanation Sections & Footer */}
      <IntelligenceSections />
    </div>
  );
}
