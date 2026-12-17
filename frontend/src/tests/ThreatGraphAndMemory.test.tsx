import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ThreatGraphPage } from "../pages/ThreatGraphPage";
import { MemoryEvolutionPage } from "../pages/MemoryEvolutionPage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation((url: string) => {
      if (url.includes("/correlation/graph")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            nodes: [
              {
                id: "account:acc-1",
                node_type: "account",
                label: "maya.sharma",
                risk_score: 88,
                severity: "critical",
                metadata: {},
              },
              {
                id: "ip:ip-1",
                node_type: "ip",
                label: "185.220.101.42",
                risk_score: 0,
                severity: "info",
                metadata: {},
              },
            ],
            edges: [
              {
                id: "edge-1",
                source: "account:acc-1",
                target: "ip:ip-1",
                relationship_type: "authenticated_from",
                evidence_type: "observed_evidence",
                confidence: 1.0,
                description: "Account maya.sharma connected from Tor IP 185.220.101.42.",
                evidence_event_ids: ["evt-1"],
                evidence_alert_ids: [],
              },
            ],
            clusters: [
              {
                cluster_id: "CLUSTER-001",
                accounts: ["maya.sharma", "vikram.rao"],
                shared_indicators: ["shared_ip", "shared_device"],
                max_risk_score: 92,
                relationship_count: 2,
                summary: "Correlated campaign cluster linking maya.sharma, vikram.rao.",
              },
            ],
          }),
        });
      }
      if (url.includes("/memory/status")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            mode: "embed",
            base_url: "http://localhost:8888",
            hindsight_available: false,
            version: null,
            error_detail: "Simulated offline daemon",
            banks: ["shadowtrace-incidents", "shadowtrace-entities", "shadowtrace-feedback"],
            provenance_counts: { pending_retry: 1 },
            category_counts: { resolution: 1 },
          }),
        });
      }
      if (url.includes("/memory/provenance")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            items: [
              {
                id: "prov-1",
                investigation_id: "inv-1",
                account_id: "acc-1",
                hindsight_bank_id: "shadowtrace-incidents",
                hindsight_fact_id: null,
                memory_category: "resolution",
                memory_type: "experience",
                direction: "retained",
                content_text: "Confirmed compromise on maya.sharma via 185.220.101.42.",
                context_label: "investigation_verdict_confirmed_malicious",
                tags: ["maya.sharma"],
                entities: [],
                occurred_start: null,
                occurred_end: null,
                relevance_score: null,
                influence_note: "Retained from analyst outcome",
                retention_status: "pending_retry",
                error_detail: "Daemon offline",
                superseded_by_id: null,
                created_at: "2026-12-10T10:15:00Z",
              },
            ],
            total: 1,
            limit: 80,
            offset: 0,
          }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ThreatGraphPage & MemoryEvolutionPage", () => {
  it("renders correlated campaign clusters and React Flow graph nodes", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ThreatGraphPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("CLUSTER-001")).toBeInTheDocument();
    expect(screen.getByText(/Correlated campaign cluster linking maya\.sharma, vikram\.rao/i)).toBeInTheDocument();
  });

  it("honestly shows Hindsight unavailable state and real provenance records", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryEvolutionPage />
      </QueryClientProvider>
    );
    expect(
      await screen.findByText(/Hindsight Service Unavailable/i)
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/Confirmed compromise on maya\.sharma via 185\.220\.101\.42/i)
    ).toBeInTheDocument();
  });
});
