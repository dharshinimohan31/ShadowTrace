import {
  Activity,
  Brain,
  CheckCircle2,
  Database,
  FileSearch,
  GitBranch,
  Lock,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { NeonCard } from "../ui/NeonCard";
import { CyberButton } from "../ui/CyberButton";

const pipelineSteps = [
  {
    step: "01",
    title: "Ingest & Normalize",
    desc: "Batch CSV and JSON identity logs are validated, deduplicated, and normalized into accounts, devices, IPs, and resources.",
    icon: Database,
  },
  {
    step: "02",
    title: "Deterministic Detection",
    desc: "Explainable Python rules detect brute-force bursts, unfamiliar devices, unusual locations, and impossible travel without LLM guesswork.",
    icon: ShieldCheck,
  },
  {
    step: "03",
    title: "Hindsight Memory Recall",
    desc: "Before reasoning, ShadowTrace queries Hindsight banks via TEMPR search to retrieve relevant historical incidents and analyst verdicts.",
    icon: Brain,
  },
  {
    step: "04",
    title: "Correlate & Reason",
    desc: "Cross-incident correlation links shared IPs, devices, and accounts, feeding compact verified evidence into the Cyber LLM adapter.",
    icon: GitBranch,
  },
];

const hindsightPillars = [
  {
    verb: "RETAIN",
    title: "Curated Investigation Outcomes",
    detail:
      "Only distilled findings, entity relationships, and analyst-confirmed verdicts are retained into isolated Hindsight banks — never raw noisy log dumps.",
  },
  {
    verb: "RECALL",
    title: "TEMPR Multi-Strategy Retrieval",
    detail:
      "Combines semantic similarity, keyword matching, entity graph traversal, and temporal awareness with full provenance back to source investigations.",
  },
  {
    verb: "REFLECT",
    title: "Cross-Incident Pattern Synthesis",
    detail:
      "Synthesizes evolving threat patterns and false-positive lessons while clearly distinguishing retrieved memory from generated AI hypotheses.",
  },
];

export function IntelligenceSections() {
  return (
    <div className="max-w-[1440px] mx-auto px-4 sm:px-8 pb-20 space-y-24">
      {/* Section 1: How ShadowTrace Works */}
      <section id="intelligence" className="pt-12 scroll-mt-20">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-10">
          <div>
            <p className="text-xs font-heading uppercase tracking-[0.28em] text-[#FF5EB5]">
              // Hybrid Cybersecurity Intelligence
            </p>
            <h2 className="font-condensed text-4xl sm:text-5xl font-extrabold uppercase tracking-wide mt-2">
              How <span className="text-[#FF1685]">ShadowTrace</span> Investigates
            </h2>
          </div>
          <p className="max-w-xl text-sm text-[#A7A1AE]">
            Deterministic detection scores the evidence first. Hindsight supplies cross-day
            organizational memory. The Cyber LLM explains facts, hypotheses, and uncertainty —
            never fabricating events.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5">
          {pipelineSteps.map(({ step, title, desc, icon: Icon }) => (
            <NeonCard key={step} className="p-6 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-5">
                  <div className="h-11 w-11 rounded-lg border border-[#FF1685]/45 bg-[#FF1685]/12 flex items-center justify-center text-[#FF5EB5]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="font-condensed text-3xl font-extrabold text-white/15">
                    {step}
                  </span>
                </div>
                <h3 className="font-heading text-xl font-bold uppercase tracking-wider text-[#F8F5FA]">
                  {title}
                </h3>
                <p className="mt-2.5 text-sm leading-relaxed text-[#A7A1AE]">{desc}</p>
              </div>
              <div className="mt-6 h-[1px] w-full bg-gradient-to-r from-[#FF1685]/60 via-[#8A43FF]/40 to-transparent" />
            </NeonCard>
          ))}
        </div>
      </section>

      {/* Section 2: Hindsight Persistent Memory */}
      <section id="memory" className="scroll-mt-20">
        <NeonCard beveled className="p-6 sm:p-10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-5">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#8A43FF]/45 bg-[#8A43FF]/15 text-[11px] font-heading uppercase tracking-[0.22em] text-[#FF5EB5]">
                <Sparkles className="h-3.5 w-3.5" />
                Persistent Agent Memory
              </div>
              <h2 className="font-condensed text-4xl sm:text-5xl font-extrabold uppercase leading-[0.98]">
                Every Investigation{" "}
                <span className="text-[#FF1685]">Makes Us Smarter</span>
              </h2>
              <p className="text-sm sm:text-base text-[#A7A1AE] leading-relaxed">
                Ordinary LLM chatbots forget everything once a session ends. ShadowTrace
                integrates <strong className="text-[#F8F5FA]">Hindsight</strong> as a first-class
                persistent memory engine — retaining analyst-confirmed outcomes, recalling relevant
                entity history across separate incidents, and exposing full memory provenance in the
                Memory Evolution Lab.
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <CyberButton to="/app/health" variant="primary" size="md">
                  Inspect Memory Service
                </CyberButton>
              </div>
            </div>

            <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-3 gap-4">
              {hindsightPillars.map((pillar) => (
                <div
                  key={pillar.verb}
                  className="rounded-xl border border-white/10 bg-[#07070D]/90 p-5 flex flex-col justify-between"
                >
                  <div>
                    <span className="inline-block px-2.5 py-0.5 rounded bg-[#FF1685]/20 border border-[#FF1685]/45 text-[11px] font-display font-bold tracking-[0.18em] text-[#FF5EB5]">
                      {pillar.verb}
                    </span>
                    <h3 className="font-heading text-lg font-bold uppercase tracking-wide mt-4 text-[#F8F5FA]">
                      {pillar.title}
                    </h3>
                    <p className="mt-2 text-xs leading-relaxed text-[#A7A1AE]">
                      {pillar.detail}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </NeonCard>
      </section>

      {/* Section 3: Analyst Workflow & Security Architecture */}
      <section id="architecture" className="scroll-mt-20 grid grid-cols-1 lg:grid-cols-2 gap-6">
        <NeonCard className="p-7 space-y-5">
          <div className="flex items-center gap-3">
            <FileSearch className="h-5 w-5 text-[#FF1685]" />
            <h3 className="font-heading text-2xl font-bold uppercase tracking-wider">
              Built for Real SOC Analysts
            </h3>
          </div>
          <p className="text-sm text-[#A7A1AE] leading-relaxed">
            Focused first on identity-based threats — suspicious logins, credential stuffing,
            impossible travel, unfamiliar devices, and abnormal resource access — before expanding
            across endpoint and network telemetry.
          </p>
          <ul className="space-y-2.5 text-sm text-[#F8F5FA]">
            {[
              "Separated observed facts, deterministic rule hits, AI hypotheses, and analyst verdicts",
              "Interactive React Flow entity-relationship graph backed by real correlation records",
              "Audit-logged case management and clean, readable PDF incident reports",
            ].map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-cyan-300 shrink-0 mt-0.5" />
                <span className="text-[#A7A1AE]">{item}</span>
              </li>
            ))}
          </ul>
        </NeonCard>

        <NeonCard className="p-7 space-y-5">
          <div className="flex items-center gap-3">
            <Lock className="h-5 w-5 text-[#FF1685]" />
            <h3 className="font-heading text-2xl font-bold uppercase tracking-wider">
              Resilient &amp; Secure by Design
            </h3>
          </div>
          <p className="text-sm text-[#A7A1AE] leading-relaxed">
            All uploaded logs and retrieved memories are treated as untrusted data. Prompt-injection
            delimiters, strict schema validation, RBAC, and human-in-the-loop confirmation protect
            every consequential action.
          </p>
          <ul className="space-y-2.5 text-sm text-[#F8F5FA]">
            {[
              "PostgreSQL 16 relational truth + Hindsight persistent memory + optional Groq/local LLM",
              "Deterministic detection continues seamlessly even if external LLM or memory services pause",
              "Genuine service telemetry on System Health — zero fabricated metrics or silent failures",
            ].map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <Activity className="h-4 w-4 text-[#FF5EB5] shrink-0 mt-0.5" />
                <span className="text-[#A7A1AE]">{item}</span>
              </li>
            ))}
          </ul>
        </NeonCard>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/10 pt-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs text-[#6F6978]">
        <div>
          <span className="font-display font-bold tracking-[0.2em] text-[#F8F5FA]">
            SHADOW<span className="text-[#FF1685]">TRACE</span>
          </span>
          <p className="mt-1">
            AI-Powered Cybersecurity Investigation &amp; Persistent Memory Platform • Hack with
            Hyderabad 4.0
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-5 font-heading uppercase tracking-widest">
          <a href="#overview" className="hover:text-[#FF5EB5] transition">
            Overview
          </a>
          <a href="#intelligence" className="hover:text-[#FF5EB5] transition">
            Intelligence
          </a>
          <a href="#memory" className="hover:text-[#FF5EB5] transition">
            Memory
          </a>
          <a href="#architecture" className="hover:text-[#FF5EB5] transition">
            Architecture
          </a>
        </div>
      </footer>
    </div>
  );
}
