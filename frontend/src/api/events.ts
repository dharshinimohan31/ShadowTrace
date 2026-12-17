import { apiRequest, getStoredToken } from "./client";
import type {
  DatasetImportResponse,
  ImportHistoryItem,
  PaginatedSecurityEvents,
} from "../types/events";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export function uploadEventsDataset(
  file: File,
  isSynthetic = true
): Promise<DatasetImportResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("is_synthetic", String(isSynthetic));
  return apiRequest<DatasetImportResponse>("/events/upload", {
    method: "POST",
    body: formData,
  });
}

export function loadSampleDataset(
  wave: "wave1" | "wave2"
): Promise<DatasetImportResponse> {
  return apiRequest<DatasetImportResponse>(`/events/sample-dataset/${wave}/load`, {
    method: "POST",
  });
}

export async function downloadSampleDataset(wave: "wave1" | "wave2"): Promise<void> {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE_URL}/events/sample-dataset/${wave}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error(`Download failed (HTTP ${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download =
    wave === "wave1"
      ? "synthetic_identity_events_wave1.csv"
      : "synthetic_identity_events_wave2.json";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function fetchEvents(params: {
  limit?: number;
  offset?: number;
  search?: string;
  outcome?: string;
  event_type?: string;
}): Promise<PaginatedSecurityEvents> {
  const qs = new URLSearchParams();
  qs.set("limit", String(params.limit ?? 25));
  qs.set("offset", String(params.offset ?? 0));
  if (params.search?.trim()) qs.set("search", params.search.trim());
  if (params.outcome?.trim()) qs.set("outcome", params.outcome.trim());
  if (params.event_type?.trim()) qs.set("event_type", params.event_type.trim());
  return apiRequest<PaginatedSecurityEvents>(`/events?${qs.toString()}`);
}

export function fetchImportHistory(): Promise<ImportHistoryItem[]> {
  return apiRequest<ImportHistoryItem[]>("/events/imports/history");
}
