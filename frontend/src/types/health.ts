export type ProbeStatus = "healthy" | "degraded" | "unavailable" | "unconfigured";

export interface ServiceProbe {
  name: string;
  status: ProbeStatus;
  checked_at: string;
  latency_ms: number | null;
  detail: string | null;
}

export interface HealthResponse {
  service: string;
  version: string;
  environment: string;
  status: "healthy" | "degraded" | "unhealthy";
  checked_at: string;
  subsystems: Record<string, ServiceProbe>;
}
