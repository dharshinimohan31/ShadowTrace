import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { InvestigationWorkspacePage } from "../pages/InvestigationWorkspacePage";
import { CaseManagementPage } from "../pages/CaseManagementPage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation((url: string) => {
      if (url.includes("/events/accounts/list")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [
            {
              id: "acc-1",
              username: "maya.sharma",
              department: "Platform Ops",
              privilege_tier: "privileged",
              sensitivity_score: 85,
            },
          ],
        });
      }
      if (url.includes("/investigations/inv-1")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            id: "inv-1",
            title: "Identity Investigation: maya.sharma",
            status: "investigating",
            primary_account_id: "acc-1",
            username: "maya.sharma",
            privilege_tier: "privileged",
            risk_score: 88,
            evidence_confidence: 0.9,
            analyst_verdict: "pending",
            summary: "Brute-force burst followed by Tor login.",
            ai_available: false,
            hindsight_available: true,
            analyst_notes: null,
            associated_devices: [],
            associated_ips: [],
            event_timeline: [],
            triggered_alerts: [],
            recalled_memories: [],
            related_incidents: [],
            findings: [],
            feedback_entries: [],
            created_at: "2026-12-10T10:00:00Z",
            updated_at: "2026-12-10T10:00:00Z",
            resolved_at: null,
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
              status: "investigating",
              primary_account_id: "acc-1",
              username: "maya.sharma",
              risk_score: 88,
              evidence_confidence: 0.9,
              analyst_verdict: "pending",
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
              description: "Investigating Tor login.",
              status: "investigating",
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
      return Promise.resolve({ ok: true, status: 200, json: async () => [] });
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("InvestigationWorkspacePage & CaseManagementPage", () => {
  it("opens confirmation modal before submitting consequential investigation verdict", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <InvestigationWorkspacePage />
      </QueryClientProvider>
    );
    const notesBox = await screen.findByPlaceholderText(
      /Document rationale to teach Hindsight/i
    );
    fireEvent.change(notesBox, { target: { value: "Confirmed Tor takeover" } });
    fireEvent.click(screen.getByRole("button", { name: /Mark Suspicious/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText(/Confirm Analyst Action/i)).toBeInTheDocument();
  });

  it("renders case list and case lifecycle details", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <CaseManagementPage />
      </QueryClientProvider>
    );
    const caseNums = await screen.findAllByText("CASE-2026-0001");
    expect(caseNums.length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Maya Sharma Account Takeover/i).length).toBeGreaterThan(0);
  });
});
