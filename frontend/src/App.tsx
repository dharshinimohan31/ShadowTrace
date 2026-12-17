import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { SystemHealthPage } from "./pages/SystemHealthPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ModulePlaceholderPage } from "./pages/ModulePlaceholderPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/app"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/app/overview" replace />} />
              <Route
                path="overview"
                element={
                  <ModulePlaceholderPage
                    title="SOC Overview Dashboard"
                    milestone="Milestone 12"
                    description="Real-time PostgreSQL event metrics, risk distribution, detection trends, memory recall indicators, and high-priority investigations."
                  />
                }
              />
              <Route
                path="events"
                element={
                  <ModulePlaceholderPage
                    title="Security Event Explorer"
                    milestone="Milestone 4"
                    description="Upload CSV/JSON identity logs, inspect normalized events, verify duplicate handling, and download synthetic sample datasets."
                  />
                }
              />
              <Route
                path="investigations"
                element={
                  <ModulePlaceholderPage
                    title="Investigation Workspace"
                    milestone="Milestone 10"
                    description="Review deterministic rule hits, retrieved Hindsight memories, Cyber LLM hypotheses, and record analyst verdicts."
                  />
                }
              />
              <Route
                path="threat-graph"
                element={
                  <ModulePlaceholderPage
                    title="Threat Intelligence Graph"
                    milestone="Milestone 11"
                    description="Interactive React Flow graph connecting accounts, devices, IPs, resources, and correlated incidents from backend evidence."
                  />
                }
              />
              <Route
                path="memory"
                element={
                  <ModulePlaceholderPage
                    title="Memory Evolution Lab"
                    milestone="Milestone 11"
                    description="Inspect real Hindsight memory banks, provenance, cross-investigation recalls, analyst feedback loops, and supersession history."
                  />
                }
              />
              <Route
                path="cases"
                element={
                  <ModulePlaceholderPage
                    title="Case Management"
                    milestone="Milestone 10"
                    description="Track SOC cases across New, Investigating, Awaiting Review, Confirmed, False Positive, and Resolved states with audit logs."
                  />
                }
              />
              <Route
                path="reports"
                element={
                  <ModulePlaceholderPage
                    title="Investigation Reports"
                    milestone="Milestone 12"
                    description="Generate clean, printable PDF incident reports separating observed facts, deterministic rules, AI hypotheses, and analyst findings."
                  />
                }
              />
              <Route
                path="ai-workspace"
                element={
                  <ModulePlaceholderPage
                    title="AI Investigation Workspace"
                    milestone="Milestone 9"
                    description="Evidence-grounded conversational investigation assistant backed by PostgreSQL records, correlation links, and Hindsight memory."
                  />
                }
              />
              <Route path="health" element={<SystemHealthPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
