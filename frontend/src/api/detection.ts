import { apiRequest } from "./client";
import type { DetectionRunResponse, PaginatedAlerts } from "../types/detection";

export function runDetectionEngine(): Promise<DetectionRunResponse> {
  return apiRequest<DetectionRunResponse>("/detection/run", {
    method: "POST",
  });
}

export function fetchAlerts(limit = 25, offset = 0): Promise<PaginatedAlerts> {
  return apiRequest<PaginatedAlerts>(`/alerts?limit=${limit}&offset=${offset}`);
}
