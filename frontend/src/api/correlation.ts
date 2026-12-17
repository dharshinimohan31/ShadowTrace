import { apiRequest } from "./client";
import type { CorrelationRunResponse, ThreatGraphResponse } from "../types/correlation";

export function runCorrelationEngine(): Promise<CorrelationRunResponse> {
  return apiRequest<CorrelationRunResponse>("/correlation/run", {
    method: "POST",
  });
}

export function fetchThreatGraph(params?: {
  min_severity?: string;
  account?: string;
}): Promise<ThreatGraphResponse> {
  const qs = new URLSearchParams();
  if (params?.min_severity) qs.set("min_severity", params.min_severity);
  if (params?.account?.trim()) qs.set("account", params.account.trim());
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return apiRequest<ThreatGraphResponse>(`/correlation/graph${suffix}`);
}
