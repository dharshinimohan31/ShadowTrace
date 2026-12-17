import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Brain,
  GitCommitHorizontal,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import {
  fetchMemoryProvenance,
  fetchMemoryStatus,
  reflectMemories,
  retryPendingMemories,
  supersedeMemory,
} from "../api/memory";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import { StatusBadge } from "../components/ui/StatusBadge";
import type { MemoryProvenanceItem } from "../types/memory";

const MEMORY_CATEGORIES = [
  "",
  "incident",
  "account",
  "device",
  "ip_location",
  "behaviour",
  "investigation",
  "analyst_feedback",
  "resolution",
  "false_positive",
  "relationship",
];

export function MemoryEvolutionPage() {
  const queryClient = useQueryClient();
  const [categoryFilter, setCategoryFilter] = useState("");
  const [directionFilter, setDirectionFilter] = useState("");

  // Reflect form
  const [reflectBank, setReflectBank] = useState<"incidents" | "entities" | "feedback">(
    "incidents"
  );
  const [reflectQuery, setReflectQuery] = useState(
    "Summarize recurring attacker IPs, devices, and analyst-confirmed outcomes across investigations."
  );
  const [reflectOutput, setReflectOutput] = useState<string | null>(null);
  const [reflectError, setReflectError] = useState<string | null>(null);

  // Supersession modal state
  const [supersedeTarget, setSupersedeTarget] = useState<MemoryProvenanceItem | null>(null);
  const [correctionNote, setCorrectionNote] = useState("");
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const statusQuery = useQuery({
    queryKey: ["memory-status"],
    queryFn: fetchMemoryStatus,
  });

  const provenanceQuery = useQuery({
    queryKey: ["memory-provenance", categoryFilter, directionFilter],
    queryFn: () =>
      fetchMemoryProvenance({
        category: categoryFilter || undefined,
        direction: directionFilter || undefined,
        limit: 80,
      }),
  });

  const retryMutation = useMutation({
    mutationFn: retryPendingMemories,
    onSuccess: (res) => {
      setActionMsg(
        `Pending sync finished: ${res.synced} synced, ${res.still_pending} still pending.`
      );
      void queryClient.invalidateQueries({ queryKey: ["memory-status"] });
      void queryClient.invalidateQueries({ queryKey: ["memory-provenance"] });
    },
  });

  const reflectMutation = useMutation({
    mutationFn: reflectMemories,
    onSuccess: (res) => {
      if (res.hindsight_available && res.text) {
        setReflectOutput(res.text);
        setReflectError(null);
      } else {
        setReflectOutput(null);
        setReflectError(res.error_detail ?? "Hindsight reflect service unavailable.");
      }
    },
    onError: (err) => {
      setReflectError(err instanceof Error ? err.message : "Reflect failed.");
    },
  });

  const supersedeMutation = useMutation({
    mutationFn: ({ id, note }: { id: string; note: string }) =>
      supersedeMemory(id, { correction_note: note, new_category: "analyst_feedback" }),
    onSuccess: () => {
      setSupersedeTarget(null);
      setCorrectionNote("");
      setActionMsg("Memory superseded with analyst correction.");
      void queryClient.invalidateQueries({ queryKey: ["memory-status"] });
      void queryClient.invalidateQueries({ queryKey: ["memory-provenance"] });
    },
  });

  function handleReflectSubmit(e: FormEvent) {
    e.preventDefault();
    if (!reflectQuery.trim()) return;
    reflectMutation.mutate({ bank: reflectBank, query: reflectQuery.trim(), budget: "mid" });
  }

  const memStatus = statusQuery.data;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
            Hindsight Persistent Memory
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">Memory Evolution Lab</h1>
        </div>

        <div className="flex items-center gap-3">
          <CyberButton
            variant="outline"
            size="sm"
            disabled={retryMutation.isPending}
            onClick={() => retryMutation.mutate()}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${retryMutation.isPending ? "animate-spin" : ""}`} />
            Sync Pending Retentions
          </CyberButton>
        </div>
      </div>

      {actionMsg && (
        <div className="rounded-lg border border-cyan-400/40 bg-cyan-400/10 px-4 py-2.5 text-xs text-cyan-200">
          {actionMsg}
        </div>
      )}

      {/* Honest Hindsight Service Banner */}
      {memStatus && !memStatus.hindsight_available && (
        <div className="rounded-xl border border-rose-500/50 bg-rose-500/10 p-4 flex items-start gap-3 text-xs text-rose-200">
          <AlertTriangle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
          <div>
            <strong className="uppercase font-heading tracking-wider block text-sm">
              Hindsight Service Unavailable ({memStatus.mode} @ {memStatus.base_url})
            </strong>
            <p className="mt-1 text-rose-200/80">
              {memStatus.error_detail ??
                "Cannot reach local hindsight-embed daemon or Hindsight Cloud. Pending retentions remain safely queued in PostgreSQL."}
            </p>
          </div>
        </div>
      )}

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <NeonCard className="p-5 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-heading uppercase tracking-wider text-[#A7A1AE]">
              Hindsight Engine
            </span>
            <StatusBadge
              status={memStatus?.hindsight_available ? "healthy" : "unavailable"}
              label={memStatus?.hindsight_available ? "Connected" : "Unavailable"}
            />
          </div>
          <div className="text-xs text-[#A7A1AE]">
            Mode: <strong className="text-[#F8F5FA]">{memStatus?.mode ?? "embed"}</strong> •{" "}
            {memStatus?.base_url ?? ""}
          </div>
          <div className="text-[11px] text-[#6F6978]">
            Banks: {memStatus?.banks.join(", ") ?? "—"}
          </div>
        </NeonCard>

        <NeonCard className="p-5 space-y-2">
          <span className="text-xs font-heading uppercase tracking-wider text-[#A7A1AE]">
            Retention &amp; Sync Provenance
          </span>
          <div className="flex flex-wrap gap-3 text-xs pt-1">
            {Object.entries(memStatus?.provenance_counts ?? {}).map(([st, count]) => (
              <div key={st} className="px-2.5 py-1 rounded border border-white/10 bg-[#07070D]">
                <span className="uppercase text-[#A7A1AE]">{st}:</span>{" "}
                <strong className="text-[#FF5EB5]">{count}</strong>
              </div>
            ))}
            {Object.keys(memStatus?.provenance_counts ?? {}).length === 0 && (
              <span className="text-[#6F6978]">No memories retained or recalled yet.</span>
            )}
          </div>
        </NeonCard>

        <NeonCard className="p-5 space-y-2">
          <span className="text-xs font-heading uppercase tracking-wider text-[#A7A1AE]">
            Active Memory Categories
          </span>
          <div className="flex flex-wrap gap-2 text-[11px] pt-1">
            {Object.entries(memStatus?.category_counts ?? {}).map(([cat, count]) => (
              <span
                key={cat}
                className="px-2 py-0.5 rounded bg-[#8A43FF]/20 border border-[#8A43FF]/40 text-[#F8F5FA]"
              >
                {cat}: {count}
              </span>
            ))}
          </div>
        </NeonCard>
      </div>

      {/* Hindsight Reflect Synthesis */}
      <NeonCard beveled className="p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-[#FF1685]" />
          <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
            Hindsight Reflect — Cross-Investigation Synthesis
          </h2>
        </div>

        <form onSubmit={handleReflectSubmit} className="flex flex-wrap gap-3">
          <select
            value={reflectBank}
            onChange={(e) =>
              setReflectBank(e.target.value as "incidents" | "entities" | "feedback")
            }
            className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-xs text-[#F8F5FA]"
          >
            <option value="incidents">Incidents Bank</option>
            <option value="entities">Entities Bank</option>
            <option value="feedback">Feedback Bank</option>
          </select>
          <input
            type="text"
            value={reflectQuery}
            onChange={(e) => setReflectQuery(e.target.value)}
            className="flex-1 min-w-[260px] rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2 text-xs text-[#F8F5FA]"
          />
          <CyberButton type="submit" size="sm" disabled={reflectMutation.isPending}>
            {reflectMutation.isPending ? "Reflecting..." : "Run Reflect"}
          </CyberButton>
        </form>

        {reflectOutput && (
          <div className="rounded-lg border border-cyan-400/35 bg-[#07070D] p-4 text-xs text-[#F8F5FA] leading-relaxed">
            {reflectOutput}
          </div>
        )}
        {reflectError && (
          <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
            {reflectError}
          </div>
        )}
      </NeonCard>

      {/* Learning Timeline & Provenance Filters */}
      <NeonCard className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Brain className="h-5 w-5 text-[#FF1685]" />
            <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
              Memory Learning Timeline &amp; Provenance ({provenanceQuery.data?.total ?? 0})
            </h2>
          </div>

          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Filter by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-1.5 text-xs"
            >
              {MEMORY_CATEGORIES.map((c) => (
                <option key={c || "all"} value={c}>
                  {c ? `Category: ${c}` : "All Categories"}
                </option>
              ))}
            </select>
            <select
              aria-label="Filter by direction"
              value={directionFilter}
              onChange={(e) => setDirectionFilter(e.target.value)}
              className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-1.5 text-xs"
            >
              <option value="">All Directions</option>
              <option value="retained">Retained</option>
              <option value="recalled">Recalled</option>
            </select>
          </div>
        </div>

        {provenanceQuery.isLoading ? (
          <p className="text-xs text-[#A7A1AE]">Loading memory provenance...</p>
        ) : !provenanceQuery.data || provenanceQuery.data.items.length === 0 ? (
          <p className="text-xs text-[#6F6978] py-8 text-center">
            No memory provenance recorded yet. Complete an investigation or submit analyst feedback
            to observe Hindsight learning evolution.
          </p>
        ) : (
          <div className="space-y-3">
            {provenanceQuery.data.items.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/10 bg-[#07070D] p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <GitCommitHorizontal className="h-4 w-4 text-[#FF1685]" />
                    <span className="px-2 py-0.5 rounded bg-[#FF1685]/20 text-[#FF5EB5] font-heading uppercase text-[10px]">
                      {item.direction}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[#8A43FF]/20 text-[#F8F5FA] font-heading uppercase text-[10px]">
                      {item.memory_category}
                    </span>
                    <span className="text-[#A7A1AE] font-mono text-[11px]">
                      {item.hindsight_bank_id}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 text-[11px]">
                    <span
                      className={`uppercase font-heading ${
                        item.retention_status === "synced"
                          ? "text-cyan-300"
                          : item.retention_status === "superseded"
                            ? "text-amber-300"
                            : "text-rose-300"
                      }`}
                    >
                      {item.retention_status}
                    </span>
                    <span className="text-[#6F6978]">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                </div>

                <p className="text-xs text-[#F8F5FA] leading-relaxed">{item.content_text}</p>

                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#6F6978]">
                  <div>
                    {item.influence_note && <span>Influence: {item.influence_note} • </span>}
                    {item.hindsight_fact_id && <span>Fact ID: {item.hindsight_fact_id}</span>}
                  </div>
                  {item.retention_status !== "superseded" && (
                    <button
                      type="button"
                      onClick={() => setSupersedeTarget(item)}
                      className="px-2.5 py-1 rounded border border-white/15 text-[#A7A1AE] hover:text-[#FF5EB5] hover:border-[#FF1685] cursor-pointer"
                    >
                      Correct / Supersede
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </NeonCard>

      {/* Supersession Modal */}
      {supersedeTarget && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4"
        >
          <NeonCard beveled className="max-w-md w-full p-6 space-y-4">
            <h3 className="font-heading text-lg font-bold uppercase text-[#FF5EB5]">
              Supersede Memory Finding
            </h3>
            <p className="text-xs text-[#A7A1AE]">
              Provide an analyst correction to supersede outdated memory{" "}
              <span className="font-mono text-[#F8F5FA]">{supersedeTarget.id.slice(0, 8)}</span>.
            </p>
            <textarea
              rows={3}
              value={correctionNote}
              onChange={(e) => setCorrectionNote(e.target.value)}
              placeholder="Explain why this historical finding should be corrected or updated..."
              className="w-full rounded-lg border border-white/15 bg-[#07070D] p-2.5 text-xs text-[#F8F5FA]"
            />
            <div className="flex justify-end gap-2">
              <CyberButton variant="outline" size="sm" onClick={() => setSupersedeTarget(null)}>
                Cancel
              </CyberButton>
              <CyberButton
                variant="primary"
                size="sm"
                disabled={correctionNote.trim().length < 5 || supersedeMutation.isPending}
                onClick={() =>
                  supersedeMutation.mutate({
                    id: supersedeTarget.id,
                    note: correctionNote.trim(),
                  })
                }
              >
                Save Correction
              </CyberButton>
            </div>
          </NeonCard>
        </div>
      )}
    </div>
  );
}
