import { apiRequest } from "./client";
import type { CaseDetailResponse, CasePriority, CaseSeverity, CaseStatus } from "../types/cases";

export function fetchCases(): Promise<CaseDetailResponse[]> {
  return apiRequest<CaseDetailResponse[]>("/cases");
}

export function createCase(payload: {
  title: string;
  description?: string;
  severity: CaseSeverity;
  priority: CasePriority;
  investigation_ids?: string[];
}): Promise<CaseDetailResponse> {
  return apiRequest<CaseDetailResponse>("/cases", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateCase(
  caseId: string,
  payload: {
    status?: CaseStatus;
    severity?: CaseSeverity;
    priority?: CasePriority;
    hypotheses?: string[];
    analyst_findings?: string[];
    remediation_notes?: string;
    resolution_summary?: string;
  }
): Promise<CaseDetailResponse> {
  return apiRequest<CaseDetailResponse>(`/cases/${caseId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function attachEvidenceToCase(
  caseId: string,
  payload: {
    evidence_type: string;
    reference_id?: string;
    summary: string;
  }
): Promise<CaseDetailResponse> {
  return apiRequest<CaseDetailResponse>(`/cases/${caseId}/evidence`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchAccountsList(): Promise<
  Array<{
    id: string;
    username: string;
    department: string | null;
    privilege_tier: string;
    sensitivity_score: number;
  }>
> {
  return apiRequest("/events/accounts/list");
}
