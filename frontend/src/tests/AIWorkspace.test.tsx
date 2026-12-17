import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AIWorkspacePage } from "../pages/AIWorkspacePage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (url.includes("/ai-workspace/query") && init?.method === "POST") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            question: "Have we seen this device or IP before?",
            answer_mode: "deterministic_fallback",
            llm_available: false,
            hindsight_available: true,
            answer_summary: "Deterministic evidence summary (2 alert(s), 1 recalled Hindsight memory).",
            observed_facts: ["Alert [RULE_REPEATED_FAILED_LOGINS]: 3 failed attempts."],
            memory_context: [
              {
                fact_id: "hs-fact-1",
                text: "Confirmed compromise on maya.sharma via 185.220.101.42.",
                type: "experience",
                context: "investigation_1_outcome",
              },
            ],
            evidence_references: ["alert-1"],
            recommended_next_steps: ["Inspect Investigation Workspace."],
            uncertainty: ["Cyber LLM unconfigured."],
          }),
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => [],
      });
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("AIWorkspacePage", () => {
  it("submits grounded investigation questions and renders recalled Hindsight memory", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <AIWorkspacePage />
      </QueryClientProvider>
    );

    expect(screen.getByRole("heading", { name: /AI Investigation Workspace/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Have we seen this device or IP before\?/i }));
    fireEvent.click(screen.getByRole("button", { name: /Ask Agent/i }));

    expect(await screen.findByText(/Confirmed compromise on maya\.sharma/i)).toBeInTheDocument();
    expect(screen.getByText(/Deterministic Fallback/i)).toBeInTheDocument();
  });
});
