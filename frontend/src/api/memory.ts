import { apiRequest } from "./client";
import type {
  MemoryProvenanceItem,
  MemoryReflectResponse,
  MemoryStatusResponse,
  PaginatedProvenance,
} from "../types/memory";

export function fetchMemoryStatus(): Promise<MemoryStatusResponse> {
  return apiRequest<MemoryStatusResponse>("/memory/status");
}

export function fetchMemoryProvenance(params?: {
  category?: string;
  direction?: string;
  limit?: number;
}): Promise<PaginatedProvenance> {
  const qs = new URLSearchParams();
  qs.set("limit", String(params?.limit ?? 60));
  if (params?.category) qs.set("category", params.category);
  if (params?.direction) qs.set("direction", params.direction);
  return apiRequest<PaginatedProvenance>(`/memory/provenance?${qs.toString()}`);
}

export function reflectMemories(payload: {
  bank: "incidents" | "entities" | "feedback";
  query: string;
  budget?: "low" | "mid" | "high";
}): Promise<MemoryReflectResponse> {
  return apiRequest<MemoryReflectResponse>("/memory/reflect", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function retryPendingMemories(): Promise<{
  attempted: number;
  synced: number;
  still_pending: number;
}> {
  return apiRequest("/memory/retry-pending", { method: "POST" });
}

export function supersedeMemory(
  provenanceId: string,
  payload: { correction_note: string; new_category?: string }
): Promise<MemoryProvenanceItem> {
  return apiRequest<MemoryProvenanceItem>(
    `/memory/provenance/${provenanceId}/supersede`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}
