import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  Cpu,
  Laptop,
  Network,
  Play,
  RefreshCw,
  Search,
  ShieldAlert,
  StickyNote,
} from "lucide-react";
import { fetchAccountsList } from "../api/cases";
import {
  addInvestigationNote,
  fetchInvestigationDetail,
  fetchInvestigations,
  rerunInvestigation,
  startInvestigation,
  submitInvestigationFeedback,
} from "../api/investigations";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { InvestigationDetail } from "../types/investigations";

interface PendingConfirmation {
  verdict: "confirmed_malicious" | "benign_true_positive" | "false_positive";
  newStatus: string;
  label: string;
}

export function InvestigationWorkspacePage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [targetUsername, setTargetUsername] = useState("");
  const [noteInput, setNoteInput] = useState("");
  const [feedbackNotes, setFeedbackNotes] = useState("");
  const [retainToHindsight, setRetainToHindsight] = useState(true);
  const [confirmAction, setConfirmAction] = useState<PendingConfirmation | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const listQuery = useQuery({
    queryKey: ["investigations-list"],
    queryFn: fetchInvestigations,
  });

  const accountsQuery = useQuery({
    queryKey: ["accounts-summary"],
    queryFn: fetchAccountsList,
  });

  const activeId = selectedId ?? listQuery.data?.[0]?.id ?? null;

  const detailQuery = useQuery({
    queryKey: ["investigation-detail", activeId],
    queryFn: () => fetchInvestigationDetail(activeId!),
    enabled: Boolean(activeId),
  });

  const startMutation = useMutation({
    mutationFn: startInvestigation,
    onSuccess: (created) => {
      setSelectedId(created.id);
      setTargetUsername("");
      setActionError(null);
      setActionMessage(`Investigation started for ${created.username}.`);
      void queryClient.invalidateQueries({ queryKey: ["investigations-list"] });
      void queryClient.invalidateQueries({ queryKey: ["investigation-detail", created.id] });
    },
    onError: (err) => {
      setActionError(err instanceof Error ? err.message : "Failed to start investigation.");
    },
  });

  const rerunMutation = useMutation({
    mutationFn: (id: string) => rerunInvestigation(id),
    onSuccess: (updated) => {
      setActionError(null);
      setActionMessage("Re-evaluated detection, Hindsight recall, correlation, and AI analysis.");
      void queryClient.invalidateQueries({ queryKey: ["investigations-list"] });
      void queryClient.invalidateQueries({ queryKey: ["investigation-detail", updated.id] });
    },
    onError: (err) => {
      setActionError(err instanceof Error ? err.message : "Re-run failed.");
    },
  });

  const noteMutation = useMutation({
    mutationFn: ({ id, note }: { id: string; note: string }) =>
      addInvestigationNote(id, { note }),
    onSuccess: (updated) => {
      setNoteInput("");
      setActionError(null);
      setActionMessage("Analyst note recorded.");
      void queryClient.invalidateQueries({ queryKey: ["investigation-detail", updated.id] });
    },
    onError: (err) => {
      setActionError(err instanceof Error ? err.message : "Failed to add note.");
    },
  });

  const feedbackMutation = useMutation({
    mutationFn: (params: {
      id: string;
      verdict: "confirmed_malicious" | "benign_true_positive" | "false_positive";
      notes: string;
      retain: boolean;
      newStatus: string;
    }) =>
      submitInvestigationFeedback(params.id, {
        verdict: params.verdict,
        correction_notes: params.notes,
        retain_to_hindsight: params.retain,
        new_status: params.newStatus,
      }),
    onSuccess: (updated) => {
      setConfirmAction(null);
      setFeedbackNotes("");
      setActionError(null);
      setActionMessage(
        `Decision saved (${updated.analyst_verdict}). Hindsight retention: ${
          updated.feedback_entries[0]?.retention_status ?? "updated"
        }.`
      );
      void queryClient.invalidateQueries({ queryKey: ["investigations-list"] });
      void queryClient.invalidateQueries({ queryKey: ["investigation-detail", updated.id] });
    },
    onError: (err) => {
      setActionError(err instanceof Error ? err.message : "Failed to save decision.");
    },
  });

  function handleStartSubmit(e: FormEvent) {
    e.preventDefault();
    if (!targetUsername.trim()) return;
    startMutation.mutate({ username: targetUsername.trim() });
  }

  function handleAddNote(e: FormEvent) {
    e.preventDefault();
    if (!activeId || noteInput.trim().length < 3) return;
    noteMutation.mutate({ id: activeId, note: noteInput.trim() });
  }

  const inv: InvestigationDetail | undefined = detailQuery.data;
  const aiFinding = inv?.findings.find((f) => f.finding_type === "ai_hypothesis");
  const aiContent = aiFinding?.content as Record<string, unknown> | undefined;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header & Start New Investigation */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
            Hybrid SOC Analysis
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">Investigation Workspace</h1>
        </div>

        <form onSubmit={handleStartSubmit} className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Select account to investigate"
            value={targetUsername}
            onChange={(e) => setTargetUsername(e.target.value)}
            className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
          >
            <option value="">Select account...</option>
            {accountsQuery.data?.map((acc) => (
              <option key={acc.id} value={acc.username}>
                {acc.username} ({acc.privilege_tier})
              </option>
            ))}
          </select>
          <CyberButton
            type="submit"
            variant="primary"
            size="sm"
            disabled={startMutation.isPending || !targetUsername}
          >
            <Play className="h-3.5 w-3.5" />
            {startMutation.isPending ? "Investigating..." : "Start Investigation"}
          </CyberButton>
        </form>
      </div>

      {actionMessage && (
        <div className="rounded-lg border border-cyan-400/40 bg-cyan-400/10 px-4 py-2.5 text-xs text-cyan-200">
          {actionMessage}
        </div>
      )}
      {actionError && (
        <div className="rounded-lg border border-rose-500/50 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {actionError}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left List of Investigations */}
        <NeonCard className="p-4 lg:col-span-4 space-y-3">
          <div className="flex items-center gap-2">
            <Search className="h-4 w-4 text-[#FF1685]" />
            <h2 className="font-heading text-sm font-bold uppercase tracking-wider">
              Investigations ({listQuery.data?.length ?? 0})
            </h2>
          </div>

          {listQuery.isLoading ? (
            <p className="text-xs text-[#A7A1AE]">Loading investigations...</p>
          ) : !listQuery.data || listQuery.data.length === 0 ? (
            <p className="text-xs text-[#6F6978] py-6 text-center">
              No investigations started yet. Select an account above to run an end-to-end
              investigation.
            </p>
          ) : (
            <div className="space-y-2 max-h-[680px] overflow-y-auto pr-1">
              {listQuery.data.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedId(item.id)}
                  className={`w-full text-left rounded-lg border p-3 transition cursor-pointer ${
                    activeId === item.id
                      ? "border-[#FF1685] bg-[#FF1685]/14"
                      : "border-white/10 bg-[#07070D] hover:border-[#FF1685]/45"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-[#F8F5FA]">{item.username}</span>
                    <span className="px-2 py-0.5 rounded bg-[#FF1685]/20 text-[#FF5EB5] font-heading text-[10px] uppercase">
                      Risk {item.risk_score}
                    </span>
                  </div>
                  <div className="text-xs text-[#A7A1AE] truncate mt-1">{item.title}</div>
                  <div className="flex items-center justify-between mt-2 text-[10px] font-heading uppercase text-[#6F6978]">
                    <span>Status: {item.status}</span>
                    <span>Verdict: {item.analyst_verdict}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </NeonCard>

        {/* Right Detailed Investigation View */}
        <div className="lg:col-span-8 space-y-5">
          {!inv ? (
            <NeonCard className="p-10 text-center text-sm text-[#A7A1AE]">
              Select or start an investigation to inspect deterministic evidence, Hindsight
              memories, correlated incidents, and AI hypotheses.
            </NeonCard>
          ) : (
            <>
              {/* Header Overview Card */}
              <NeonCard beveled className="p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="text-[11px] font-mono text-[#6F6978]">ID: {inv.id}</div>
                    <h2 className="font-display text-2xl font-bold mt-1">{inv.title}</h2>
                    <div className="flex flex-wrap gap-3 mt-2 text-xs text-[#A7A1AE]">
                      <span>
                        Account: <strong className="text-[#F8F5FA]">{inv.username}</strong> (
                        {inv.privilege_tier})
                      </span>
                      <span>
                        Risk Score:{" "}
                        <strong className="text-[#FF5EB5]">{inv.risk_score}/100</strong>
                      </span>
                      <span>
                        Confidence:{" "}
                        <strong className="text-cyan-300">
                          {Math.round(inv.evidence_confidence * 100)}%
                        </strong>
                      </span>
                      <span>
                        Verdict:{" "}
                        <strong className="text-[#F8F5FA] uppercase">{inv.analyst_verdict}</strong>
                      </span>
                    </div>
                  </div>

                  <CyberButton
                    variant="outline"
                    size="sm"
                    disabled={rerunMutation.isPending}
                    onClick={() => rerunMutation.mutate(inv.id)}
                  >
                    <RefreshCw
                      className={`h-3.5 w-3.5 ${rerunMutation.isPending ? "animate-spin" : ""}`}
                    />
                    Re-run Analysis
                  </CyberButton>
                </div>

                <p className="text-sm text-[#F8F5FA] leading-relaxed bg-[#07070D]/80 rounded-lg border border-white/10 p-4">
                  {inv.summary}
                </p>

                {/* Associated Devices & IPs */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-lg border border-white/10 bg-[#07070D] p-3.5 space-y-1.5">
                    <div className="flex items-center gap-1.5 font-heading uppercase tracking-wider text-[#FF5EB5]">
                      <Laptop className="h-3.5 w-3.5" />
                      Associated Devices ({inv.associated_devices.length})
                    </div>
                    {inv.associated_devices.map((d, i) => (
                      <div key={i} className="text-[#A7A1AE]">
                        <span className="text-[#F8F5FA]">{String(d.fingerprint)}</span> •{" "}
                        {String(d.os_name ?? "?")} / {String(d.browser ?? "?")} (
                        {d.is_managed ? "Managed" : "Unmanaged"})
                      </div>
                    ))}
                  </div>

                  <div className="rounded-lg border border-white/10 bg-[#07070D] p-3.5 space-y-1.5">
                    <div className="flex items-center gap-1.5 font-heading uppercase tracking-wider text-[#FF5EB5]">
                      <Network className="h-3.5 w-3.5" />
                      Associated IP Addresses ({inv.associated_ips.length})
                    </div>
                    {inv.associated_ips.map((ip, i) => (
                      <div key={i} className="text-[#A7A1AE]">
                        <span className="text-[#F8F5FA]">{String(ip.ip)}</span> •{" "}
                        {String(ip.city ?? "")}, {String(ip.country ?? "Unknown")}
                        {ip.is_vpn_or_tor ? " [VPN/Tor]" : ""}
                      </div>
                    ))}
                  </div>
                </div>
              </NeonCard>

              {/* Triggered Rules & Retrieved Hindsight Memories */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Triggered Rules &amp; Evidence ({inv.triggered_alerts.length})
                    </h3>
                  </div>
                  {inv.triggered_alerts.map((al, i) => (
                    <div
                      key={i}
                      className="rounded border border-white/10 bg-[#07070D] p-3 text-xs space-y-1"
                    >
                      <div className="flex justify-between font-semibold text-[#F8F5FA]">
                        <span>{String(al.rule_name)}</span>
                        <span className="text-[#FF5EB5]">Risk {String(al.risk_score)}</span>
                      </div>
                      <p className="text-[#A7A1AE]">{String(al.reason)}</p>
                    </div>
                  ))}
                </NeonCard>

                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Brain className="h-4 w-4 text-[#FF1685]" />
                      <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                        Retrieved Hindsight Memories ({inv.recalled_memories.length})
                      </h3>
                    </div>
                    <span className="text-[10px] font-heading uppercase text-[#A7A1AE]">
                      {inv.hindsight_available ? "Online" : "Unavailable"}
                    </span>
                  </div>
                  {inv.recalled_memories.length === 0 ? (
                    <p className="text-xs text-[#6F6978]">
                      {inv.hindsight_available
                        ? "No matching historical Hindsight memories found yet."
                        : "Hindsight service unavailable during recall."}
                    </p>
                  ) : (
                    inv.recalled_memories.map((m, i) => (
                      <div
                        key={i}
                        className="rounded border border-[#FF1685]/30 bg-[#07070D] p-3 text-xs space-y-1"
                      >
                        <div className="flex justify-between text-[10px] uppercase text-[#FF5EB5]">
                          <span>
                            {String(m.hindsight_bank_id)} • {String(m.memory_category)}
                          </span>
                          <span>{String(m.direction)}</span>
                        </div>
                        <p className="text-[#A7A1AE]">{String(m.content_text)}</p>
                      </div>
                    ))
                  )}
                </NeonCard>
              </div>

              {/* AI Analysis & Related Incidents */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <NeonCard className="p-5 space-y-2.5">
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      AI Hypotheses, Next Steps &amp; Uncertainty
                    </h3>
                  </div>
                  {aiContent ? (
                    <div className="space-y-2 text-xs text-[#A7A1AE]">
                      <div>
                        <strong className="text-[#F8F5FA]">Possible Explanations:</strong>{" "}
                        {((aiContent.possible_explanations as string[]) ?? []).join(" • ") || "None"}
                      </div>
                      <div>
                        <strong className="text-cyan-300">Recommended Next Steps:</strong>{" "}
                        {((aiContent.recommended_next_steps as string[]) ?? []).join(" • ") || "None"}
                      </div>
                      <div>
                        <strong className="text-amber-300">Uncertainty:</strong>{" "}
                        {((aiContent.uncertainty as string[]) ?? []).join(" • ") || "None"}
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-[#6F6978]">
                      AI analysis unavailable; operating on verified deterministic telemetry.
                    </p>
                  )}
                </NeonCard>

                <NeonCard className="p-5 space-y-2.5">
                  <div className="flex items-center gap-2">
                    <Network className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Related Historical Incidents ({inv.related_incidents.length})
                    </h3>
                  </div>
                  {inv.related_incidents.length === 0 ? (
                    <p className="text-xs text-[#6F6978]">No cross-account correlations detected.</p>
                  ) : (
                    inv.related_incidents.map((rel, i) => (
                      <div key={i} className="text-xs text-[#A7A1AE] border-l-2 border-[#8A43FF] pl-2.5">
                        <span className="text-[#FF5EB5] uppercase text-[10px] block">
                          {String(rel.relationship_type)} ({String(rel.evidence_type)})
                        </span>
                        {String(rel.description)}
                      </div>
                    ))
                  )}
                </NeonCard>
              </div>

              {/* Event Timeline */}
              <NeonCard className="p-5 space-y-3 overflow-x-auto">
                <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                  Account Event Timeline ({inv.event_timeline.length})
                </h3>
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-white/10 font-heading uppercase text-[#A7A1AE]">
                      <th className="py-2 pr-3">Timestamp</th>
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2 pr-3">Outcome</th>
                      <th className="py-2 pr-3">IP / Country</th>
                      <th className="py-2">Resource</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {inv.event_timeline.map((ev, i) => (
                      <tr key={i}>
                        <td className="py-2 pr-3 font-mono text-[#A7A1AE]">
                          {String(ev.timestamp).slice(0, 19).replace("T", " ")}
                        </td>
                        <td className="py-2 pr-3 text-[#FF5EB5]">{String(ev.event_type)}</td>
                        <td className="py-2 pr-3">{String(ev.outcome)}</td>
                        <td className="py-2 pr-3 text-[#A7A1AE]">
                          {String(ev.ip ?? "—")} ({String(ev.country ?? "—")})
                        </td>
                        <td className="py-2 text-[#A7A1AE]">{String(ev.resource ?? "—")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </NeonCard>

              {/* Analyst Notes & Consequential Verdict Actions */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <StickyNote className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Analyst Notes
                    </h3>
                  </div>
                  {inv.analyst_notes && (
                    <pre className="whitespace-pre-wrap text-xs text-[#A7A1AE] bg-[#07070D] p-3 rounded border border-white/10">
                      {inv.analyst_notes}
                    </pre>
                  )}
                  <form onSubmit={handleAddNote} className="space-y-2">
                    <textarea
                      rows={2}
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      placeholder="Add investigative note or manual observation..."
                      className="w-full rounded-lg border border-white/15 bg-[#07070D] p-2.5 text-xs text-[#F8F5FA]"
                    />
                    <CyberButton
                      type="submit"
                      variant="outline"
                      size="sm"
                      disabled={noteMutation.isPending || noteInput.trim().length < 3}
                    >
                      Save Note
                    </CyberButton>
                  </form>
                </NeonCard>

                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-cyan-300" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Final Analyst Decision &amp; Hindsight Learning
                    </h3>
                  </div>
                  <textarea
                    rows={2}
                    value={feedbackNotes}
                    onChange={(e) => setFeedbackNotes(e.target.value)}
                    placeholder="Document rationale to teach Hindsight for future investigations..."
                    className="w-full rounded-lg border border-white/15 bg-[#07070D] p-2.5 text-xs text-[#F8F5FA]"
                  />
                  <label className="inline-flex items-center gap-2 text-xs text-[#A7A1AE] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={retainToHindsight}
                      onChange={(e) => setRetainToHindsight(e.target.checked)}
                      className="accent-[#FF1685]"
                    />
                    Retain validated outcome into Hindsight memory
                  </label>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <CyberButton
                      variant="primary"
                      size="sm"
                      disabled={feedbackNotes.trim().length < 5}
                      onClick={() =>
                        setConfirmAction({
                          verdict: "confirmed_malicious",
                          newStatus: "confirmed",
                          label: "Mark as Suspicious / Confirmed Malicious",
                        })
                      }
                    >
                      Mark Suspicious
                    </CyberButton>
                    <CyberButton
                      variant="outline"
                      size="sm"
                      disabled={feedbackNotes.trim().length < 5}
                      onClick={() =>
                        setConfirmAction({
                          verdict: "false_positive",
                          newStatus: "false_positive",
                          label: "Mark as Legitimate (False Positive)",
                        })
                      }
                    >
                      Mark Legitimate
                    </CyberButton>
                    <CyberButton
                      variant="ghost"
                      size="sm"
                      disabled={feedbackNotes.trim().length < 5}
                      onClick={() =>
                        setConfirmAction({
                          verdict: "benign_true_positive",
                          newStatus: "resolved",
                          label: "Resolve Investigation",
                        })
                      }
                    >
                      Resolve Case
                    </CyberButton>
                  </div>
                </NeonCard>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Analyst Confirmation Modal for Consequential Actions */}
      {confirmAction && inv && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4"
        >
          <NeonCard beveled className="max-w-md w-full p-6 space-y-4">
            <div className="flex items-center gap-2.5 text-[#FF5EB5]">
              <AlertTriangle className="h-5 w-5" />
              <h3 className="font-heading text-lg font-bold uppercase tracking-wider">
                Confirm Analyst Action
              </h3>
            </div>
            <p className="text-xs text-[#A7A1AE] leading-relaxed">
              You are about to execute <strong className="text-[#F8F5FA]">{confirmAction.label}</strong>{" "}
              for account <strong className="text-[#F8F5FA]">{inv.username}</strong>.
              {retainToHindsight
                ? " This verdict and rationale will be retained into Hindsight persistent memory and audited."
                : " This verdict will be audited in PostgreSQL without retaining to Hindsight."}
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <CyberButton
                variant="outline"
                size="sm"
                onClick={() => setConfirmAction(null)}
              >
                Cancel
              </CyberButton>
              <CyberButton
                variant="primary"
                size="sm"
                disabled={feedbackMutation.isPending}
                onClick={() =>
                  feedbackMutation.mutate({
                    id: inv.id,
                    verdict: confirmAction.verdict,
                    notes: feedbackNotes.trim(),
                    retain: retainToHindsight,
                    newStatus: confirmAction.newStatus,
                  })
                }
              >
                {feedbackMutation.isPending ? "Saving..." : "Confirm Decision"}
              </CyberButton>
            </div>
          </NeonCard>
        </div>
      )}
    </div>
  );
}
