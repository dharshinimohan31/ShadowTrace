import { useState, type FormEvent } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Bot, Brain, FileCheck2, Send, ShieldAlert } from "lucide-react";
import { fetchInvestigations, queryAIWorkspace } from "../api/investigations";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { AIWorkspaceQueryResponse } from "../types/investigations";

const suggestedPrompts = [
  "Why was this account flagged?",
  "Have we seen this device or IP before?",
  "Are there related incidents across previous days?",
  "What should the analyst investigate next?",
];

export function AIWorkspacePage() {
  const [question, setQuestion] = useState("");
  const [accountUsername, setAccountUsername] = useState("");
  const [investigationId, setInvestigationId] = useState("");
  const [history, setHistory] = useState<AIWorkspaceQueryResponse[]>([]);
  const [error, setError] = useState<string | null>(null);

  const investigationsQuery = useQuery({
    queryKey: ["investigations-list"],
    queryFn: fetchInvestigations,
  });

  const queryMutation = useMutation({
    mutationFn: queryAIWorkspace,
    onSuccess: (data) => {
      setHistory((prev) => [data, ...prev]);
      setQuestion("");
      setError(null);
    },
    onError: (err) => {
      setError(err instanceof Error ? err.message : "Workspace query failed.");
    },
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    queryMutation.mutate({
      question: question.trim(),
      account_username: accountUsername.trim() || undefined,
      investigation_id: investigationId || undefined,
    });
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
          Evidence-Grounded Reasoning
        </p>
        <h1 className="font-display text-3xl font-bold mt-1">AI Investigation Workspace</h1>
        <p className="text-sm text-[#A7A1AE] mt-1">
          Ask investigative questions backed by PostgreSQL telemetry, deterministic rules,
          cross-incident correlation, and Hindsight memory recall.
        </p>
      </div>

      <NeonCard className="p-5 space-y-4">
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                Scope to Account (optional)
              </label>
              <input
                type="text"
                value={accountUsername}
                onChange={(e) => setAccountUsername(e.target.value)}
                placeholder="e.g. vikram.rao or maya.sharma"
                className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
              />
            </div>

            <div>
              <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                Link Investigation (optional)
              </label>
              <select
                value={investigationId}
                onChange={(e) => setInvestigationId(e.target.value)}
                className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
              >
                <option value="">All SOC Telemetry</option>
                {investigationsQuery.data?.map((inv) => (
                  <option key={inv.id} value={inv.id}>
                    {inv.username} — {inv.title} (Risk {inv.risk_score})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {suggestedPrompts.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => setQuestion(prompt)}
                className="px-3 py-1 rounded-full border border-[#FF1685]/35 bg-[#FF1685]/10 text-xs text-[#FF5EB5] hover:bg-[#FF1685]/20 transition cursor-pointer"
              >
                {prompt}
              </button>
            ))}
          </div>

          <div className="flex gap-3">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask an investigation question grounded in evidence..."
              className="flex-1 rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2.5 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
            />
            <CyberButton
              type="submit"
              variant="primary"
              size="md"
              disabled={queryMutation.isPending || question.trim().length < 3}
            >
              <Send className="h-4 w-4" />
              {queryMutation.isPending ? "Analyzing..." : "Ask Agent"}
            </CyberButton>
          </div>
        </form>

        {error && (
          <div className="rounded border border-rose-500/50 bg-rose-500/10 p-3 text-xs text-rose-300">
            {error}
          </div>
        )}
      </NeonCard>

      {/* Conversational Evidence Responses */}
      <div className="space-y-4">
        {history.length === 0 ? (
          <NeonCard className="p-10 text-center space-y-2">
            <Bot className="h-8 w-8 text-[#FF1685] mx-auto" />
            <p className="text-sm text-[#A7A1AE]">
              Submit a question above to inspect correlated evidence, recalled Hindsight
              memories, and recommended next steps.
            </p>
          </NeonCard>
        ) : (
          history.map((item, idx) => (
            <NeonCard key={`${item.question}-${idx}`} beveled className="p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
                <div className="font-heading text-lg font-bold text-[#F8F5FA]">
                  Q: {item.question}
                </div>
                <div className="flex items-center gap-2 text-[11px] font-heading uppercase">
                  <span
                    className={`px-2.5 py-0.5 rounded-full border ${
                      item.answer_mode === "cyber_llm"
                        ? "border-cyan-400/45 bg-cyan-400/10 text-cyan-300"
                        : "border-amber-400/45 bg-amber-400/10 text-amber-300"
                    }`}
                  >
                    {item.answer_mode === "cyber_llm" ? "Cyber LLM" : "Deterministic Fallback"}
                  </span>
                  <span
                    className={`px-2.5 py-0.5 rounded-full border ${
                      item.hindsight_available
                        ? "border-[#FF1685]/50 bg-[#FF1685]/15 text-[#FF5EB5]"
                        : "border-white/15 bg-white/5 text-[#A7A1AE]"
                    }`}
                  >
                    Hindsight: {item.hindsight_available ? "Online" : "Unavailable"}
                  </span>
                </div>
              </div>

              <p className="text-sm text-[#F8F5FA] leading-relaxed">{item.answer_summary}</p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="rounded-lg border border-white/10 bg-[#07070D] p-4 space-y-2">
                  <div className="flex items-center gap-1.5 font-heading uppercase tracking-wider text-cyan-300">
                    <FileCheck2 className="h-4 w-4" />
                    Observed Facts
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-[#A7A1AE]">
                    {item.observed_facts.map((fact, i) => (
                      <li key={i}>{fact}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg border border-[#FF1685]/30 bg-[#07070D] p-4 space-y-2">
                  <div className="flex items-center gap-1.5 font-heading uppercase tracking-wider text-[#FF5EB5]">
                    <Brain className="h-4 w-4" />
                    Retrieved Hindsight Memories ({item.memory_context.length})
                  </div>
                  {item.memory_context.length > 0 ? (
                    <ul className="space-y-2 text-[#A7A1AE]">
                      {item.memory_context.map((mem) => (
                        <li key={mem.fact_id} className="border-l-2 border-[#FF1685]/60 pl-2.5">
                          <span className="text-[10px] uppercase text-[#FF5EB5] block">
                            [{mem.type}] {mem.fact_id}
                          </span>
                          {mem.text}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-[#6F6978]">No historical memories matched this query.</p>
                  )}
                </div>
              </div>

              {item.uncertainty.length > 0 && (
                <div className="rounded-lg border border-amber-400/30 bg-amber-400/5 px-3.5 py-2.5 text-xs text-amber-200 flex items-start gap-2">
                  <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-amber-300" />
                  <div>
                    <strong>Uncertainty &amp; Gaps:</strong> {item.uncertainty.join(" | ")}
                  </div>
                </div>
              )}
            </NeonCard>
          ))
        )}
      </div>
    </div>
  );
}
