import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { EventExplorerPage } from "../pages/EventExplorerPage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation((url: string) => {
      if (url.includes("/events/imports/history")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => [],
        });
      }
      if (url.includes("/alerts")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            items: [
              {
                id: "aaaa1111-1111-1111-1111-111111111111",
                rule_id: "RULE_REPEATED_FAILED_LOGINS",
                rule_name: "Repeated Failed Logins / Brute-Force Burst",
                severity: "high",
                risk_score: 76,
                evidence_confidence: 0.89,
                score_breakdown: { final_risk_score: 76 },
                risk_indicators: ["repeated_failed_logins"],
                triggering_event_ids: ["11111111-1111-1111-1111-111111111111"],
                account_id: "33333333-3333-3333-3333-333333333333",
                username: "maya.sharma",
                privilege_tier: "privileged",
                reason: "Account 'maya.sharma' recorded 5 failed login attempts.",
                status: "open",
                analyst_verdict: "pending",
                detected_at: "2026-12-10T10:03:00Z",
              },
            ],
            total: 1,
            limit: 15,
            offset: 0,
          }),
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({
          items: [
            {
              id: "11111111-1111-1111-1111-111111111111",
              dataset_id: "22222222-2222-2222-2222-222222222222",
              event_timestamp: "2026-12-10T10:01:00Z",
              event_type: "user_login",
              outcome: "failure",
              source_system: "okta_synth",
              is_synthetic: true,
              account: {
                id: "33333333-3333-3333-3333-333333333333",
                username: "maya.sharma",
                department: "Platform Ops",
                privilege_tier: "privileged",
                sensitivity_score: 85,
              },
              device: {
                id: "44444444-4444-4444-4444-444444444444",
                fingerprint: "dev-unknown-404",
                os_name: "Linux",
                browser: "HeadlessChrome",
                is_managed: false,
              },
              ip_address: {
                id: "55555555-5555-5555-5555-555555555555",
                ip: "185.220.101.42",
                country: "Germany",
                city: "Frankfurt",
                latitude: 50.11,
                longitude: 8.68,
                is_vpn_or_tor: true,
              },
              resource: {
                id: "66666666-6666-6666-6666-666666666666",
                name: "sso-portal",
                category: "identity",
                sensitivity_level: "high",
              },
              normalized_details: {},
            },
          ],
          total: 1,
          limit: 20,
          offset: 0,
        }),
      });
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("EventExplorerPage", () => {
  it("renders synthetic dataset actions, normalized events, and deterministic alerts", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <EventExplorerPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("heading", { name: /Security Event Explorer/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Load Synthetic Wave 1/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Run Detection/i })).toBeInTheDocument();
    expect(await screen.findByText("maya.sharma")).toBeInTheDocument();
    expect(await screen.findByText(/Risk 76 \(high\)/i)).toBeInTheDocument();
  });
});
