import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { OverviewDashboardPage } from "../pages/OverviewDashboardPage";
import { ReportsPage } from "../pages/ReportsPage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation((url: string) => {
      if (url.includes("/dashboard/overview")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            kpis: {
              total_events: 26,
              suspicious_events: 11,
              critical_alerts: 2,
              high_risk_accounts: 3,
              open_investigations: 2,
              cases_awaiting_review: 1,
              total_cases: 1,
              memory_references_count: 4,
            },
            risk_distribution: [
              { severity: "critical", count: 2 },
              { severity: "high", count: 4 },
            ],
            activity_trends: [{ bucket: "2026-12-10", events: 18, suspicious: 7, alerts: 5 }],
            high_priority_investigations: [
              {
                id: "inv-1",
                title: "Identity Investigation: maya.sharma",
                username: "maya.sharma",
                status: "confirmed",
                risk_score: 88,
                analyst_verdict: "confirmed_malicious",
                hindsight_available: true,
              },
            ],
            recent_alerts: [],
            memory_activity: [],
            recent_analyst_actions: [],
          }),
        });
      }
      if (url.includes("/health")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            service: "ShadowTrace",
            version: "0.1.0",
            environment: "test",
            status: "healthy",
            checked_at: "2026-12-17T00:00:00Z",
            subsystems: {
              backend: { name: "backend", status: "healthy", checked_at: "", latency_ms: 0, detail: "OK" },
            },
          }),
        });
      }
      if (url.includes("/investigations")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: "inv-1",
              title: "Identity Investigation: maya.sharma",
              status: "confirmed",
              primary_account_id: "acc-1",
              username: "maya.sharma",
              risk_score: 88,
              evidence_confidence: 0.9,
              analyst_verdict: "confirmed_malicious",
              ai_available: false,
              hindsight_available: true,
              created_at: "2026-12-10T10:00:00Z",
              updated_at: "2026-12-10T10:00:00Z",
            },
          ],
        });
      }
      if (url.includes("/cases")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: "case-1",
              case_number: "CASE-2026-0001",
              title: "Maya Sharma Account Takeover",
              description: "",
              status: "confirmed",
              severity: "critical",
              priority: "p1",
              assigned_to: null,
              assigned_username: "soc_admin",
              hypotheses: [],
              analyst_findings: [],
              remediation_notes: null,
              resolution_summary: null,
              attached_investigations: [],
              evidence_items: [],
              audit_history: [],
              created_at: "2026-12-10T10:00:00Z",
              updated_at: "2026-12-10T10:00:00Z",
              resolved_at: null,
            },
          ],
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("OverviewDashboardPage & ReportsPage", () => {
  it("renders backend-derived KPI counts and high-priority investigations", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <OverviewDashboardPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("26")).toBeInTheDocument();
    expect(screen.getByText("maya.sharma")).toBeInTheDocument();
    expect(screen.getByText("Risk 88")).toBeInTheDocument();
  });

  it("renders export buttons for investigations and cases on ReportsPage", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <ReportsPage />
      </QueryClientProvider>
    );
    expect(await screen.findByText(/Identity Investigation: maya\.sharma/i)).toBeInTheDocument();
    expect(await screen.findByText(/CASE-2026-0001/i)).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Export PDF/i })).toHaveLength(2);
  });
});
