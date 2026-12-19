import type { ProbeStatus } from "../../types/health";

const styles: Record<ProbeStatus, string> = {
  healthy: "border-cyan-400/45 bg-cyan-400/10 text-cyan-300",
  degraded: "border-amber-400/45 bg-amber-400/10 text-amber-300",
  unavailable: "border-rose-500/50 bg-rose-500/15 text-rose-300",
  unconfigured: "border-white/15 bg-white/5 text-[#A7A1AE]",
};

export function StatusBadge({
  status,
  label,
}: {
  status: ProbeStatus;
  label?: string;
}) {
  return (
    <span
      className={`inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-heading font-semibold uppercase tracking-wider border ${styles[status]}`}
    >
      <span
        className={`h-1.5 w-1.5 shrink-0 rounded-full ${
          status === "healthy"
            ? "bg-cyan-300 shadow-[0_0_8px_#22d3ee]"
            : status === "degraded"
              ? "bg-amber-300"
              : status === "unavailable"
                ? "bg-rose-400"
                : "bg-[#A7A1AE]"
        }`}
      />
      {label ?? status}
    </span>
  );
}
