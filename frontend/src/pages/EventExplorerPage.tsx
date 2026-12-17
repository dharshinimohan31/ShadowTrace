import { useState, type ChangeEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Database,
  Download,
  FileUp,
  Search,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import {
  downloadSampleDataset,
  fetchEvents,
  fetchImportHistory,
  loadSampleDataset,
  uploadEventsDataset,
} from "../api/events";
import { fetchAlerts, runDetectionEngine } from "../api/detection";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { DatasetImportResponse, SecurityEventItem } from "../types/events";
import type { DetectionRunResponse } from "../types/detection";

export function EventExplorerPage() {
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [outcome, setOutcome] = useState("");
  const [pageOffset, setPageOffset] = useState(0);
  const pageLimit = 20;

  const [isSyntheticUpload, setIsSyntheticUpload] = useState(true);
  const [lastImport, setLastImport] = useState<DatasetImportResponse | null>(null);
  const [lastDetection, setLastDetection] = useState<DetectionRunResponse | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedEvent, setSelectedEvent] = useState<SecurityEventItem | null>(null);

  const eventsQuery = useQuery({
    queryKey: ["security-events", pageOffset, search, outcome],
    queryFn: () =>
      fetchEvents({
        limit: pageLimit,
        offset: pageOffset,
        search,
        outcome,
      }),
  });

  const historyQuery = useQuery({
    queryKey: ["import-history"],
    queryFn: fetchImportHistory,
  });

  const alertsQuery = useQuery({
    queryKey: ["deterministic-alerts"],
    queryFn: () => fetchAlerts(15, 0),
  });

  const detectionMutation = useMutation({
    mutationFn: runDetectionEngine,
    onSuccess: (data) => {
      setLastDetection(data);
      void queryClient.invalidateQueries({ queryKey: ["deterministic-alerts"] });
    },
    onError: (err) => {
      setUploadError(err instanceof Error ? err.message : "Detection run failed.");
    },
  });

  const uploadMutation = useMutation({
    mutationFn: ({ file, synthetic }: { file: File; synthetic: boolean }) =>
      uploadEventsDataset(file, synthetic),
    onSuccess: (data) => {
      setLastImport(data);
      setUploadError(null);
      setPageOffset(0);
      void queryClient.invalidateQueries({ queryKey: ["security-events"] });
      void queryClient.invalidateQueries({ queryKey: ["import-history"] });
    },
    onError: (err) => {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    },
  });

  const sampleLoadMutation = useMutation({
    mutationFn: (wave: "wave1" | "wave2") => loadSampleDataset(wave),
    onSuccess: (data) => {
      setLastImport(data);
      setUploadError(null);
      setPageOffset(0);
      void queryClient.invalidateQueries({ queryKey: ["security-events"] });
      void queryClient.invalidateQueries({ queryKey: ["import-history"] });
    },
    onError: (err) => {
      setUploadError(err instanceof Error ? err.message : "Failed to load sample dataset.");
    },
  });

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadError(null);
    uploadMutation.mutate({ file, synthetic: isSyntheticUpload });
    e.target.value = "";
  }

  const total = eventsQuery.data?.total ?? 0;
  const items = eventsQuery.data?.items ?? [];

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
            Ingestion &amp; Normalization
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">Security Event Explorer</h1>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <CyberButton
            variant="outline"
            size="sm"
            onClick={() => void downloadSampleDataset("wave1")}
          >
            <Download className="h-3.5 w-3.5" />
            Wave 1 CSV
          </CyberButton>
          <CyberButton
            variant="outline"
            size="sm"
            onClick={() => void downloadSampleDataset("wave2")}
          >
            <Download className="h-3.5 w-3.5" />
            Wave 2 JSON
          </CyberButton>
          <CyberButton
            variant="primary"
            size="sm"
            disabled={sampleLoadMutation.isPending}
            onClick={() => sampleLoadMutation.mutate("wave1")}
          >
            <Sparkles className="h-3.5 w-3.5" />
            Load Synthetic Wave 1
          </CyberButton>
          <CyberButton
            variant="outline"
            size="sm"
            disabled={sampleLoadMutation.isPending}
            onClick={() => sampleLoadMutation.mutate("wave2")}
          >
            Load Synthetic Wave 2
          </CyberButton>
          <CyberButton
            variant="primary"
            size="sm"
            disabled={detectionMutation.isPending}
            onClick={() => detectionMutation.mutate()}
          >
            <ShieldAlert className="h-3.5 w-3.5" />
            {detectionMutation.isPending ? "Evaluating..." : "Run Detection"}
          </CyberButton>
        </div>
      </div>

      {/* Upload & Validation Panel */}
      <NeonCard className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <FileUp className="h-5 w-5 text-[#FF1685]" />
            <div>
              <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
                Upload Security Dataset (.csv / .json)
              </h2>
              <p className="text-xs text-[#A7A1AE]">
                Events are validated, normalized into accounts/devices/IPs/resources, and
                SHA-256 deduplicated.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex items-center gap-2 text-xs text-[#A7A1AE] cursor-pointer">
              <input
                type="checkbox"
                checked={isSyntheticUpload}
                onChange={(e) => setIsSyntheticUpload(e.target.checked)}
                className="accent-[#FF1685]"
              />
              Mark as synthetic demonstration data
            </label>

            <label className="st-glow-btn inline-flex items-center gap-2 px-4 py-2 rounded-md text-xs font-heading font-bold uppercase tracking-wider cursor-pointer">
              <FileUp className="h-3.5 w-3.5" />
              {uploadMutation.isPending ? "Ingesting..." : "Choose File"}
              <input
                type="file"
                accept=".csv,.json"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          </div>
        </div>

        {uploadError && (
          <div className="rounded-lg border border-rose-500/50 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
            {uploadError}
          </div>
        )}

        {lastImport && (
          <div className="rounded-xl border border-cyan-400/35 bg-[#07070D] p-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-[#F8F5FA]">
                Imported: {lastImport.filename}{" "}
                {lastImport.is_synthetic && (
                  <span className="ml-2 px-2 py-0.5 rounded bg-[#8A43FF]/25 text-[#FF5EB5] font-heading uppercase text-[10px]">
                    Synthetic Demo Data
                  </span>
                )}
              </span>
              <span className="text-[#A7A1AE]">
                Total: {lastImport.total_rows} • Inserted:{" "}
                <strong className="text-cyan-300">{lastImport.inserted_rows}</strong> •
                Duplicates: {lastImport.duplicate_rows} • Invalid:{" "}
                <strong className="text-amber-300">{lastImport.invalid_rows}</strong>
              </span>
            </div>

            {lastImport.invalid_row_samples.length > 0 && (
              <div className="pt-2 border-t border-white/10 text-xs text-amber-300 space-y-1">
                <div className="flex items-center gap-1.5 font-semibold">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  Invalid Row Samples
                </div>
                {lastImport.invalid_row_samples.slice(0, 5).map((sample) => (
                  <div key={sample.row_number} className="text-[#A7A1AE]">
                    Row {sample.row_number}: {sample.reason}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </NeonCard>

      {/* Search & Filter Bar */}
      <NeonCard className="p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="h-4 w-4 text-[#6F6978] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPageOffset(0);
            }}
            placeholder="Search username, IP, country, device, or resource..."
            className="w-full rounded-lg border border-white/15 bg-[#07070D] pl-9 pr-3 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
          />
        </div>

        <select
          aria-label="Filter by outcome"
          value={outcome}
          onChange={(e) => {
            setOutcome(e.target.value);
            setPageOffset(0);
          }}
          className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm text-[#F8F5FA]"
        >
          <option value="">All Outcomes</option>
          <option value="success">Success</option>
          <option value="failure">Failure</option>
          <option value="blocked">Blocked</option>
        </select>

        <div className="text-xs text-[#A7A1AE] font-heading uppercase tracking-wider">
          {total} Normalized Events
        </div>
      </NeonCard>

      {/* Events Table + Detail Drawer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <NeonCard className={`p-5 overflow-x-auto ${selectedEvent ? "lg:col-span-8" : "lg:col-span-12"}`}>
          {eventsQuery.isLoading ? (
            <p className="text-sm text-[#A7A1AE] py-8 text-center">
              Loading normalized security events...
            </p>
          ) : items.length === 0 ? (
            <div className="py-12 text-center space-y-2">
              <Database className="h-8 w-8 text-[#FF1685] mx-auto" />
              <p className="text-sm text-[#A7A1AE]">
                No security events ingested yet. Upload a CSV/JSON log or click{" "}
                <span className="text-[#FF5EB5]">Load Synthetic Wave 1</span>.
              </p>
            </div>
          ) : (
            <>
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-white/10 font-heading uppercase tracking-wider text-[#A7A1AE]">
                    <th className="py-2.5 pr-3">Timestamp (UTC)</th>
                    <th className="py-2.5 pr-3">Account</th>
                    <th className="py-2.5 pr-3">Event</th>
                    <th className="py-2.5 pr-3">Outcome</th>
                    <th className="py-2.5 pr-3">Source IP</th>
                    <th className="py-2.5 pr-3">Device</th>
                    <th className="py-2.5">Resource</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {items.map((ev) => (
                    <tr
                      key={ev.id}
                      onClick={() => setSelectedEvent(ev)}
                      className={`cursor-pointer transition hover:bg-[#FF1685]/10 ${
                        selectedEvent?.id === ev.id ? "bg-[#FF1685]/15" : ""
                      }`}
                    >
                      <td className="py-2.5 pr-3 font-mono text-[#A7A1AE] whitespace-nowrap">
                        {new Date(ev.event_timestamp).toISOString().replace("T", " ").slice(0, 19)}
                      </td>
                      <td className="py-2.5 pr-3 font-semibold text-[#F8F5FA]">
                        {ev.account.username}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-[#FF5EB5]">{ev.event_type}</td>
                      <td className="py-2.5 pr-3">
                        <span
                          className={`px-2 py-0.5 rounded uppercase font-heading text-[10px] ${
                            ev.outcome === "failure" || ev.outcome === "blocked"
                              ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                              : "bg-cyan-400/15 text-cyan-300 border border-cyan-400/35"
                          }`}
                        >
                          {ev.outcome}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-[#A7A1AE]">
                        {ev.ip_address?.ip ?? "—"}
                        {ev.ip_address?.country ? ` (${ev.ip_address.country})` : ""}
                      </td>
                      <td className="py-2.5 pr-3 text-[#A7A1AE]">
                        {ev.device?.fingerprint ?? "—"}
                      </td>
                      <td className="py-2.5 text-[#A7A1AE]">{ev.resource?.name ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="mt-4 flex items-center justify-between text-xs text-[#A7A1AE]">
                <span>
                  Showing {pageOffset + 1}–{Math.min(pageOffset + items.length, total)} of {total}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={pageOffset === 0}
                    onClick={() => setPageOffset((p) => Math.max(0, p - pageLimit))}
                    className="px-3 py-1 rounded border border-white/15 disabled:opacity-40 cursor-pointer"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={pageOffset + pageLimit >= total}
                    onClick={() => setPageOffset((p) => p + pageLimit)}
                    className="px-3 py-1 rounded border border-white/15 disabled:opacity-40 cursor-pointer"
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </NeonCard>

        {selectedEvent && (
          <NeonCard className="p-5 lg:col-span-4 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-base font-bold uppercase tracking-wider text-[#FF5EB5]">
                Event Inspection
              </h3>
              <button
                type="button"
                aria-label="Close event inspection"
                onClick={() => setSelectedEvent(null)}
                className="p-1 text-[#A7A1AE] hover:text-white cursor-pointer"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="text-xs space-y-2 text-[#A7A1AE]">
              <div>
                <span className="text-[#6F6978] uppercase">Account:</span>{" "}
                <strong className="text-[#F8F5FA]">{selectedEvent.account.username}</strong> (
                {selectedEvent.account.privilege_tier})
              </div>
              <div>
                <span className="text-[#6F6978] uppercase">IP / Geo:</span>{" "}
                {selectedEvent.ip_address
                  ? `${selectedEvent.ip_address.ip} • ${selectedEvent.ip_address.city ?? ""}, ${selectedEvent.ip_address.country ?? ""}`
                  : "None"}
                {selectedEvent.ip_address?.is_vpn_or_tor && (
                  <span className="ml-2 text-rose-300 font-semibold">[VPN/Tor]</span>
                )}
              </div>
              <div>
                <span className="text-[#6F6978] uppercase">Device:</span>{" "}
                {selectedEvent.device
                  ? `${selectedEvent.device.fingerprint} (${selectedEvent.device.os_name ?? "?"} / ${selectedEvent.device.browser ?? "?"})`
                  : "None"}
              </div>
              <div>
                <span className="text-[#6F6978] uppercase">Resource:</span>{" "}
                {selectedEvent.resource
                  ? `${selectedEvent.resource.name} [${selectedEvent.resource.sensitivity_level}]`
                  : "None"}
              </div>
              <div>
                <span className="text-[#6F6978] uppercase">Dataset Origin:</span>{" "}
                {selectedEvent.is_synthetic ? "Synthetic Demo Data" : "Operational Upload"}
              </div>
            </div>
          </NeonCard>
        )}
      </div>

      {/* Deterministic Alerts Preview */}
      <NeonCard className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-[#FF1685]" />
            <h2 className="font-heading text-base font-bold uppercase tracking-wider">
              Deterministic Detection Alerts ({alertsQuery.data?.total ?? 0})
            </h2>
          </div>
          {lastDetection && (
            <span className="text-xs text-cyan-300">
              Evaluated {lastDetection.events_evaluated} events •{" "}
              {lastDetection.new_alerts_created} new alert(s) •{" "}
              {lastDetection.duplicate_alerts_skipped} skipped
            </span>
          )}
        </div>

        {alertsQuery.data && alertsQuery.data.items.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {alertsQuery.data.items.slice(0, 6).map((alert) => (
              <div
                key={alert.id}
                className="rounded-lg border border-white/10 bg-[#07070D] p-3.5 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-heading font-bold uppercase tracking-wider text-[#F8F5FA]">
                    {alert.username} • {alert.rule_name}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-[#FF1685]/20 border border-[#FF1685]/45 text-[10px] font-heading uppercase text-[#FF5EB5]">
                    Risk {alert.risk_score} ({alert.severity})
                  </span>
                </div>
                <p className="text-xs text-[#A7A1AE]">{alert.reason}</p>
                <div className="text-[11px] text-[#6F6978]">
                  Confidence: {Math.round(alert.evidence_confidence * 100)}% • Verdict:{" "}
                  {alert.analyst_verdict}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-[#6F6978]">
            No alerts generated yet. Ingest events and click Run Detection to evaluate identity rules.
          </p>
        )}
      </NeonCard>

      {/* Import History */}
      <NeonCard className="p-5 overflow-x-auto">
        <h2 className="font-heading text-base font-bold uppercase tracking-wider mb-3">
          Dataset Import History
        </h2>
        {historyQuery.data && historyQuery.data.length > 0 ? (
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 font-heading uppercase tracking-wider text-[#A7A1AE]">
                <th className="py-2 pr-3">Filename</th>
                <th className="py-2 pr-3">Format</th>
                <th className="py-2 pr-3">Inserted</th>
                <th className="py-2 pr-3">Duplicates</th>
                <th className="py-2 pr-3">Invalid</th>
                <th className="py-2">Imported At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {historyQuery.data.map((item) => (
                <tr key={item.id}>
                  <td className="py-2 pr-3 text-[#F8F5FA]">
                    {item.filename}{" "}
                    {item.is_synthetic && (
                      <span className="ml-1.5 text-[10px] text-[#FF5EB5]">(Synthetic)</span>
                    )}
                  </td>
                  <td className="py-2 pr-3 uppercase text-[#A7A1AE]">{item.file_format}</td>
                  <td className="py-2 pr-3 text-cyan-300">{item.inserted_rows}</td>
                  <td className="py-2 pr-3 text-[#A7A1AE]">{item.duplicate_rows}</td>
                  <td className="py-2 pr-3 text-amber-300">{item.invalid_rows}</td>
                  <td className="py-2 text-[#6F6978]">
                    {new Date(item.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-xs text-[#6F6978]">No datasets imported yet.</p>
        )}
      </NeonCard>
    </div>
  );
}
