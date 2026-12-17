import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FileText } from "lucide-react";
import { fetchCases } from "../api/cases";
import { downloadPdfReport } from "../api/dashboard";
import { fetchInvestigations } from "../api/investigations";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";

export function ReportsPage() {
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const investigationsQuery = useQuery({
    queryKey: ["investigations-list"],
    queryFn: fetchInvestigations,
  });

  const casesQuery = useQuery({
    queryKey: ["soc-cases"],
    queryFn: fetchCases,
  });

  async function handleExport(kind: "investigation" | "case", id: string) {
    setError(null);
    setDownloadingId(id);
    try {
      await downloadPdfReport(kind, id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "PDF export failed.");
    } finally {
      setDownloadingId(null);
    }
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
          Executive &amp; Incident Documentation
        </p>
        <h1 className="font-display text-3xl font-bold mt-1">Investigation Reports</h1>
        <p className="text-sm text-[#A7A1AE] mt-1">
          Export clean, printable PDF reports strictly separating Observed Facts, Deterministic
          Detection Results, Hindsight Memory References, AI Hypotheses, and Analyst Findings.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/50 bg-rose-500/10 p-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <NeonCard className="p-5 space-y-4">
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-[#FF1685]" />
            <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
              Investigation PDF Reports
            </h2>
          </div>

          {!investigationsQuery.data || investigationsQuery.data.length === 0 ? (
            <p className="text-xs text-[#6F6978]">
              No investigations available yet. Start an investigation to export its PDF report.
            </p>
          ) : (
            <div className="space-y-2.5">
              {investigationsQuery.data.map((inv) => (
                <div
                  key={inv.id}
                  className="rounded-lg border border-white/10 bg-[#07070D] p-3.5 flex items-center justify-between gap-3"
                >
                  <div>
                    <div className="text-sm font-semibold text-[#F8F5FA]">{inv.title}</div>
                    <div className="text-xs text-[#A7A1AE]">
                      {inv.username} • Risk {inv.risk_score}/100 • Verdict: {inv.analyst_verdict}
                    </div>
                  </div>
                  <CyberButton
                    variant="primary"
                    size="sm"
                    disabled={downloadingId === inv.id}
                    onClick={() => void handleExport("investigation", inv.id)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    {downloadingId === inv.id ? "Generating..." : "Export PDF"}
                  </CyberButton>
                </div>
              ))}
            </div>
          )}
        </NeonCard>

        <NeonCard className="p-5 space-y-4">
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-[#8A43FF]" />
            <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
              SOC Case PDF Reports
            </h2>
          </div>

          {!casesQuery.data || casesQuery.data.length === 0 ? (
            <p className="text-xs text-[#6F6978]">
              No cases available yet. Open a case in Case Management to generate a PDF report.
            </p>
          ) : (
            <div className="space-y-2.5">
              {casesQuery.data.map((c) => (
                <div
                  key={c.id}
                  className="rounded-lg border border-white/10 bg-[#07070D] p-3.5 flex items-center justify-between gap-3"
                >
                  <div>
                    <div className="text-sm font-semibold text-[#F8F5FA]">
                      {c.case_number} — {c.title}
                    </div>
                    <div className="text-xs text-[#A7A1AE]">
                      Severity: {c.severity.toUpperCase()} • Status: {c.status}
                    </div>
                  </div>
                  <CyberButton
                    variant="outline"
                    size="sm"
                    disabled={downloadingId === c.id}
                    onClick={() => void handleExport("case", c.id)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    {downloadingId === c.id ? "Generating..." : "Export PDF"}
                  </CyberButton>
                </div>
              ))}
            </div>
          )}
        </NeonCard>
      </div>
    </div>
  );
}
