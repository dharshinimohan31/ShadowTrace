import { RefreshCw, Server, Database, Brain, Cpu } from "lucide-react";
import { useHealthQuery } from "../api/health";
import type { ProbeStatus } from "../types/health";

const statusStyles: Record<ProbeStatus, string> = {
  healthy: "border-cyan-400/40 bg-cyan-400/10 text-cyan-300",
  degraded: "border-amber-400/40 bg-amber-400/10 text-amber-300",
  unavailable: "border-rose-500/50 bg-rose-500/10 text-rose-300",
  unconfigured: "border-slate-500/40 bg-slate-500/10 text-slate-300",
};

const iconMap: Record<string, typeof Server> = {
  backend: Server,
  postgresql: Database,
  hindsight: Brain,
  llm: Cpu,
};

export function SystemHealthPage() {
  const { data, isLoading, isError, error, refetch, isFetching } = useHealthQuery();

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-[#FF5EB5] font-heading">
            Live Telemetry
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">System Health</h1>
        </div>
        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="st-glow-btn inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-heading uppercase tracking-wider disabled:opacity-60 cursor-pointer"
        >
          <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
          Re-check Probes
        </button>
      </div>

      {isLoading && (
        <div className="st-panel rounded-xl p-6 text-[#A7A1AE]">
          Probing backend subsystems...
        </div>
      )}

      {isError && (
        <div className="st-panel rounded-xl p-6 border-rose-500/50 text-rose-300">
          Backend health endpoint unreachable:{" "}
          {error instanceof Error ? error.message : "Unknown network error"}
        </div>
      )}

      {data && (
        <>
          <div className="st-panel rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-widest text-[#A7A1AE]">
                Platform Status
              </div>
              <div className="font-display text-2xl font-bold mt-1 uppercase">
                {data.status}
              </div>
            </div>
            <div className="text-right text-sm text-[#A7A1AE]">
              <div>
                {data.service} v{data.version} ({data.environment})
              </div>
              <div>Last checked: {new Date(data.checked_at).toLocaleString()}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Object.entries(data.subsystems).map(([key, probe]) => {
              const Icon = iconMap[key] ?? Server;
              return (
                <div key={key} className="st-panel rounded-xl p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <Icon className="h-5 w-5 text-[#FF1685]" />
                      <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
                        {probe.name}
                      </h2>
                    </div>
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase border ${
                        statusStyles[probe.status]
                      }`}
                    >
                      {probe.status}
                    </span>
                  </div>
                  <p className="text-sm text-[#A7A1AE]">
                    {probe.detail ?? "No diagnostic detail reported."}
                  </p>
                  {probe.latency_ms !== null && (
                    <div className="text-xs text-[#6F6978]">
                      Probe latency: {probe.latency_ms} ms
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
