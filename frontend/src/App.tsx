import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { SystemHealthPage } from "./pages/SystemHealthPage";
import { SettingsPage } from "./pages/SettingsPage";
import { EventExplorerPage } from "./pages/EventExplorerPage";
import { AIWorkspacePage } from "./pages/AIWorkspacePage";
import { InvestigationWorkspacePage } from "./pages/InvestigationWorkspacePage";
import { CaseManagementPage } from "./pages/CaseManagementPage";
import { ThreatGraphPage } from "./pages/ThreatGraphPage";
import { MemoryEvolutionPage } from "./pages/MemoryEvolutionPage";
import { OverviewDashboardPage } from "./pages/OverviewDashboardPage";
import { ReportsPage } from "./pages/ReportsPage";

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
              <Route path="overview" element={<OverviewDashboardPage />} />
              <Route path="events" element={<EventExplorerPage />} />
              <Route path="investigations" element={<InvestigationWorkspacePage />} />
              <Route path="threat-graph" element={<ThreatGraphPage />} />
              <Route path="memory" element={<MemoryEvolutionPage />} />
              <Route path="cases" element={<CaseManagementPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="ai-workspace" element={<AIWorkspacePage />} />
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
