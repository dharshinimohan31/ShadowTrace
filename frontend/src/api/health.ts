import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "./client";
import type { HealthResponse } from "../types/health";

export function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health");
}

export function useHealthQuery() {
  return useQuery({
    queryKey: ["system-health"],
    queryFn: fetchHealth,
    refetchInterval: 15_000,
    retry: 1,
  });
}
