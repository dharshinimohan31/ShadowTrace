import { apiRequest, getStoredToken } from "./client";
import type { DashboardOverviewResponse } from "../types/dashboard";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export function fetchDashboardOverview(): Promise<DashboardOverviewResponse> {
  return apiRequest<DashboardOverviewResponse>("/dashboard/overview");
}

export async function downloadPdfReport(
  kind: "investigation" | "case",
  id: string
): Promise<void> {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE_URL}/reports/${kind}/${id}/pdf`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error(`Failed to generate PDF report (HTTP ${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `shadowtrace_${kind}_${id.slice(0, 8)}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
