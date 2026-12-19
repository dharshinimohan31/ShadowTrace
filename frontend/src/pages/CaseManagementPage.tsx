import { useEffect, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, History, PlusCircle, ShieldCheck } from "lucide-react";
import { attachEvidenceToCase, createCase, fetchCases, updateCase } from "../api/cases";
import { fetchInvestigations } from "../api/investigations";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { CasePriority, CaseSeverity, CaseStatus } from "../types/cases";

export function CaseManagementPage() {
  const queryClient = useQueryClient();
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);

  // Create case form
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState<CaseSeverity>("high");
  const [priority, setPriority] = useState<CasePriority>("p2");
  const [attachInvId, setAttachInvId] = useState("");

  // Evidence / resolution forms
  const [evidenceSummary, setEvidenceSummary] = useState("");
  const [remediationNotes, setRemediationNotes] = useState("");
  const [resolutionSummary, setResolutionSummary] = useState("");
  const [statusUpdate, setStatusUpdate] = useState<CaseStatus>("investigating");
  const [message, setMessage] = useState<string | null>(null);

  const casesQuery = useQuery({
    queryKey: ["soc-cases"],
    queryFn: fetchCases,
  });

  const investigationsQuery = useQuery({
    queryKey: ["investigations-list"],
    queryFn: fetchInvestigations,
  });

  const createMutation = useMutation({
    mutationFn: createCase,
    onSuccess: (created) => {
      setSelectedCaseId(created.id);
      setTitle("");
      setDescription("");
      setAttachInvId("");
      setMessage(`Created ${created.case_number}.`);
      void queryClient.invalidateQueries({ queryKey: ["soc-cases"] });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Parameters<typeof updateCase>[1] }) =>
      updateCase(id, payload),
    onSuccess: (updated) => {
      setMessage(`Updated ${updated.case_number} (${updated.status}).`);
      void queryClient.invalidateQueries({ queryKey: ["soc-cases"] });
    },
  });

  const evidenceMutation = useMutation({
    mutationFn: ({ id, summary }: { id: string; summary: string }) =>
      attachEvidenceToCase(id, { evidence_type: "analyst_evidence", summary }),
    onSuccess: () => {
      setEvidenceSummary("");
      setMessage("Evidence item attached and audited.");
      void queryClient.invalidateQueries({ queryKey: ["soc-cases"] });
    },
  });

  const activeCase =
    casesQuery.data?.find((c) => c.id === selectedCaseId) ?? casesQuery.data?.[0];

  useEffect(() => {
    if (activeCase) {
      setStatusUpdate((activeCase.status as CaseStatus) || "investigating");
      setRemediationNotes(activeCase.remediation_notes ?? "");
      setResolutionSummary(activeCase.resolution_summary ?? "");
    }
  }, [
    activeCase?.id,
    activeCase?.status,
    activeCase?.remediation_notes,
    activeCase?.resolution_summary,
  ]);

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (title.trim().length < 3) return;
    createMutation.mutate({
      title: title.trim(),
      description: description.trim(),
      severity,
      priority,
      investigation_ids: attachInvId ? [attachInvId] : [],
    });
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
          Incident Lifecycle &amp; Audit
        </p>
        <h1 className="font-display text-3xl font-bold mt-1">Case Management</h1>
      </div>

      {message && (
        <div className="rounded-lg border border-cyan-400/40 bg-cyan-400/10 px-4 py-2.5 text-xs text-cyan-200">
          {message}
        </div>
      )}

      {/* Create Case Panel */}
      <NeonCard className="p-5">
        <div className="flex items-center gap-2 mb-3">
          <PlusCircle className="h-4 w-4 text-[#FF1685]" />
          <h2 className="font-heading text-base font-bold uppercase tracking-wider">
            Open New SOC Case
          </h2>
        </div>
        <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Case title (e.g. Privileged Account Takeover Campaign)"
            className="md:col-span-5 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
          />
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value as CaseSeverity)}
            className="md:col-span-2 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as CasePriority)}
            className="md:col-span-1 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
          >
            <option value="p1">P1</option>
            <option value="p2">P2</option>
            <option value="p3">P3</option>
            <option value="p4">P4</option>
          </select>
          <select
            value={attachInvId}
            onChange={(e) => setAttachInvId(e.target.value)}
            className="md:col-span-2 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
          >
            <option value="">Link investigation...</option>
            {investigationsQuery.data?.map((inv) => (
              <option key={inv.id} value={inv.id}>
                {inv.username} (Risk {inv.risk_score})
              </option>
            ))}
          </select>
          <CyberButton
            type="submit"
            variant="primary"
            size="sm"
            disabled={createMutation.isPending}
            className="md:col-span-2"
          >
            Create Case
          </CyberButton>
        </form>
      </NeonCard>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Cases List */}
        <NeonCard className="p-4 lg:col-span-4 space-y-2.5">
          <div className="flex items-center gap-2">
            <Briefcase className="h-4 w-4 text-[#FF1685]" />
            <h2 className="font-heading text-sm font-bold uppercase tracking-wider">
              Active Cases ({casesQuery.data?.length ?? 0})
            </h2>
          </div>

          {casesQuery.data?.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedCaseId(c.id)}
              className={`w-full text-left rounded-lg border p-3 transition cursor-pointer ${
                activeCase?.id === c.id
                  ? "border-[#FF1685] bg-[#FF1685]/14"
                  : "border-white/10 bg-[#07070D] hover:border-[#FF1685]/45"
              }`}
            >
              <div className="flex justify-between text-xs font-heading uppercase text-[#FF5EB5]">
                <span>{c.case_number}</span>
                <span>
                  {c.severity} / {c.priority}
                </span>
              </div>
              <div className="text-sm font-semibold text-[#F8F5FA] mt-1">{c.title}</div>
              <div className="text-[11px] text-[#A7A1AE] mt-1 uppercase">Status: {c.status}</div>
            </button>
          ))}
        </NeonCard>

        {/* Active Case Workspace */}
        <div className="lg:col-span-8 space-y-5">
          {!activeCase ? (
            <NeonCard className="p-10 text-center text-sm text-[#A7A1AE]">
              Create or select a SOC case to manage investigations, evidence, remediation, and
              audit history.
            </NeonCard>
          ) : (
            <>
              <NeonCard beveled className="p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="text-xs font-mono text-[#FF5EB5]">{activeCase.case_number}</div>
                    <h2 className="font-display text-2xl font-bold mt-1">{activeCase.title}</h2>
                    <div className="text-xs text-[#A7A1AE] mt-1">
                      Assigned: {activeCase.assigned_username ?? "Unassigned"} • Status:{" "}
                      <strong className="text-[#F8F5FA] uppercase">{activeCase.status}</strong>
                    </div>
                  </div>
                </div>

                {/* Status & Resolution Update */}
                <div className="grid grid-cols-1 md:grid-cols-12 gap-3 pt-2">
                  <select
                    value={statusUpdate}
                    onChange={(e) => setStatusUpdate(e.target.value as CaseStatus)}
                    className="md:col-span-3 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-xs text-[#F8F5FA]"
                  >
                    <option value="new">New</option>
                    <option value="investigating">Investigating</option>
                    <option value="awaiting_review">Awaiting Review</option>
                    <option value="confirmed">Confirmed</option>
                    <option value="false_positive">False Positive</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                  <input
                    type="text"
                    value={remediationNotes}
                    onChange={(e) => setRemediationNotes(e.target.value)}
                    placeholder="Remediation steps taken..."
                    className="md:col-span-4 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-xs text-[#F8F5FA]"
                  />
                  <input
                    type="text"
                    value={resolutionSummary}
                    onChange={(e) => setResolutionSummary(e.target.value)}
                    placeholder="Resolution summary..."
                    className="md:col-span-3 rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-xs text-[#F8F5FA]"
                  />
                  <CyberButton
                    variant="primary"
                    size="sm"
                    onClick={() =>
                      updateMutation.mutate({
                        id: activeCase.id,
                        payload: {
                          status: statusUpdate,
                          remediation_notes: remediationNotes || undefined,
                          resolution_summary: resolutionSummary || undefined,
                        },
                      })
                    }
                    className="md:col-span-2"
                  >
                    Update
                  </CyberButton>
                </div>
              </NeonCard>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Attached Investigations &amp; Evidence
                    </h3>
                  </div>
                  <div className="space-y-2 text-xs">
                    {activeCase.attached_investigations.map((inv) => (
                      <div
                        key={inv.id}
                        className="rounded border border-white/10 bg-[#07070D] p-2.5 flex justify-between"
                      >
                        <span className="text-[#F8F5FA]">{inv.username}</span>
                        <span className="text-[#FF5EB5]">
                          Risk {inv.risk_score} ({inv.analyst_verdict})
                        </span>
                      </div>
                    ))}
                    {activeCase.evidence_items.map((ev) => (
                      <div
                        key={ev.id}
                        className="rounded border border-cyan-400/25 bg-[#07070D] p-2.5 text-[#A7A1AE]"
                      >
                        <span className="text-cyan-300 uppercase text-[10px] block">
                          {ev.evidence_type}
                        </span>
                        {ev.summary}
                      </div>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={evidenceSummary}
                      onChange={(e) => setEvidenceSummary(e.target.value)}
                      placeholder="Attach new evidence summary..."
                      className="flex-1 rounded-lg border border-white/15 bg-[#07070D] px-3 py-1.5 text-xs text-[#F8F5FA]"
                    />
                    <CyberButton
                      variant="outline"
                      size="sm"
                      disabled={evidenceSummary.trim().length < 3}
                      onClick={() =>
                        evidenceMutation.mutate({
                          id: activeCase.id,
                          summary: evidenceSummary.trim(),
                        })
                      }
                    >
                      Attach
                    </CyberButton>
                  </div>
                </NeonCard>

                <NeonCard className="p-5 space-y-3">
                  <div className="flex items-center gap-2">
                    <History className="h-4 w-4 text-[#FF1685]" />
                    <h3 className="font-heading text-base font-bold uppercase tracking-wider">
                      Case Audit History ({activeCase.audit_history.length})
                    </h3>
                  </div>
                  <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
                    {activeCase.audit_history.map((a) => (
                      <div key={a.id} className="border-l-2 border-[#FF1685]/50 pl-2.5 text-[#A7A1AE]">
                        <div className="text-[#F8F5FA] font-mono">{a.action}</div>
                        <div className="text-[11px] text-[#6F6978]">
                          {a.actor_username ?? "system"} • {new Date(a.created_at).toLocaleString()}
                        </div>
                      </div>
                    ))}
                  </div>
                </NeonCard>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
