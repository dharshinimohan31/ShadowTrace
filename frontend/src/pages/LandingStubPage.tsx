import { Link } from "react-router-dom";
import { ArrowRight, ShieldCheck } from "lucide-react";

export function LandingStubPage() {
  return (
    <section className="max-w-5xl mx-auto py-16 px-4">
      <div className="st-panel rounded-2xl p-10 relative overflow-hidden">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-pink-500/30 bg-pink-500/10 text-xs uppercase tracking-[0.2em] text-[#FF5EB5] mb-6">
          <ShieldCheck className="h-3.5 w-3.5" />
          Milestone 1 Foundation Shell
        </div>
        <h1 className="font-display text-4xl sm:text-6xl font-extrabold tracking-tight leading-tight">
          EVERY THREAT.{" "}
          <span className="text-[#FF1685] block">LEAVES A TRACE.</span>
        </h1>
        <p className="mt-5 text-[#A7A1AE] max-w-2xl text-lg">
          ShadowTrace intelligence platform foundation is running. Verify live backend, PostgreSQL, Hindsight, and LLM subsystem telemetry on the System Health console.
        </p>
        <div className="mt-8 flex flex-wrap gap-4">
          <Link
            to="/app/health"
            className="st-glow-btn inline-flex items-center gap-2 px-6 py-3 rounded-lg font-heading font-semibold tracking-wider uppercase"
          >
            Inspect System Health
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}
