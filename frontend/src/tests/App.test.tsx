import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { App } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { ProtectedRoute } from "../components/layout/ProtectedRoute";

beforeAll(() => {
  Object.defineProperty(window, "matchMedia", {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });
});

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        service: "ShadowTrace",
        version: "0.1.0",
        environment: "test",
        status: "healthy",
        checked_at: "2026-12-17T00:00:00Z",
        subsystems: {
          backend: {
            name: "backend",
            status: "healthy",
            checked_at: "2026-12-17T00:00:00Z",
            latency_ms: 0,
            detail: "OK",
          },
          postgresql: {
            name: "postgresql",
            status: "healthy",
            checked_at: "2026-12-17T00:00:00Z",
            latency_ms: 2,
            detail: "OK",
          },
          hindsight: {
            name: "hindsight",
            status: "unavailable",
            checked_at: "2026-12-17T00:00:00Z",
            latency_ms: null,
            detail: "Not started",
          },
          llm: {
            name: "llm",
            status: "unconfigured",
            checked_at: "2026-12-17T00:00:00Z",
            latency_ms: null,
            detail: "None",
          },
        },
      }),
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ShadowTrace Landing & Auth Shell", () => {
  it("renders the cinematic cyberpunk hero, 3D assets, WebGL fallback, and sections", () => {
    render(<App />);
    expect(screen.getByText(/EVERY THREAT\./i)).toBeInTheDocument();
    expect(screen.getByText(/LEAVES A TRACE\./i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Launch Investigation/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Launch Platform/i })).toBeInTheDocument();
    expect(screen.getByAltText(/ShadowTrace Cyber Guardian/i)).toBeInTheDocument();
    expect(screen.getByAltText(/3D Cyber AI Shield/i)).toBeInTheDocument();
    expect(screen.getByAltText(/3D Hindsight Memory Core/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Holographic threat globe/i)).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /How ShadowTrace Investigates/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /Every Investigation Makes Us Smarter/i })
    ).toBeInTheDocument();
  });

  it("toggles responsive mobile navigation menu", () => {
    render(<App />);
    const toggle = screen.getByRole("button", { name: /Open menu/i });
    fireEvent.click(toggle);
    expect(screen.getByRole("button", { name: /Close menu/i })).toBeInTheDocument();
  });

  it("redirects unauthenticated users away from protected routes", () => {
    window.sessionStorage.clear();
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/app/overview"]}>
            <Routes>
              <Route path="/login" element={<div>Login Gate</div>} />
              <Route
                path="/app/overview"
                element={
                  <ProtectedRoute>
                    <div>Secret SOC Overview</div>
                  </ProtectedRoute>
                }
              />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );
    expect(screen.queryByText(/Secret SOC Overview/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Login Gate/i)).toBeInTheDocument();
  });
});
