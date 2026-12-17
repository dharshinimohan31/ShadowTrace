import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";

const OverviewDashboardPage = lazy(() =>
  import("./pages/OverviewDashboardPage").then((m) => ({ default: m.OverviewDashboardPage }))
);
const EventExplorerPage = lazy(() =>
  import("./pages/EventExplorerPage").then((m) => ({ default: m.EventExplorerPage }))
);
const InvestigationWorkspacePage = lazy(() =>
  import("./pages/InvestigationWorkspacePage").then((m) => ({
    default: m.InvestigationWorkspacePage,
  }))
);
const ThreatGraphPage = lazy(() =>
  import("./pages/ThreatGraphPage").then((m) => ({ default: m.ThreatGraphPage }))
);
const MemoryEvolutionPage = lazy(() =>
  import("./pages/MemoryEvolutionPage").then((m) => ({ default: m.MemoryEvolutionPage }))
);
const CaseManagementPage = lazy(() =>
  import("./pages/CaseManagementPage").then((m) => ({ default: m.CaseManagementPage }))
);
const AIWorkspacePage = lazy(() =>
  import("./pages/AIWorkspacePage").then((m) => ({ default: m.AIWorkspacePage }))
);
const ReportsPage = lazy(() =>
  import("./pages/ReportsPage").then((m) => ({ default: m.ReportsPage }))
);
const SystemHealthPage = lazy(() =>
  import("./pages/SystemHealthPage").then((m) => ({ default: m.SystemHealthPage }))
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);

function RouteLoadingFallback() {
  return (
    <div className="st-panel rounded-xl p-8 text-sm font-heading uppercase tracking-widest text-[#A7A1AE]">
      Loading ShadowTrace module...
    </div>
  );
}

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
          <Suspense fallback={<RouteLoadingFallback />}>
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
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
