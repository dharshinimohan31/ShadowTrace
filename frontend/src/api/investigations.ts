import { apiRequest } from "./client";
import type {
  AIWorkspaceQueryResponse,
  InvestigationDetail,
  InvestigationSummaryItem,
} from "../types/investigations";

export function fetchInvestigations(): Promise<InvestigationSummaryItem[]> {
  return apiRequest<InvestigationSummaryItem[]>("/investigations");
}

export function startInvestigation(payload: {
  username?: string;
  account_id?: string;
  title?: string;
}): Promise<InvestigationDetail> {
  return apiRequest<InvestigationDetail>("/investigations/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchInvestigationDetail(id: string): Promise<InvestigationDetail> {
  return apiRequest<InvestigationDetail>(`/investigations/${id}`);
}

export function rerunInvestigation(id: string): Promise<InvestigationDetail> {
  return apiRequest<InvestigationDetail>(`/investigations/${id}/rerun`, {
    method: "POST",
  });
}

export function submitInvestigationFeedback(
  id: string,
  payload: {
    verdict: "confirmed_malicious" | "benign_true_positive" | "false_positive";
    correction_notes: string;
    retain_to_hindsight: boolean;
    new_status?: string;
  }
): Promise<InvestigationDetail> {
  return apiRequest<InvestigationDetail>(`/investigations/${id}/feedback`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function addInvestigationNote(
  id: string,
  payload: { note: string; evidence_refs?: string[] }
): Promise<InvestigationDetail> {
  return apiRequest<InvestigationDetail>(`/investigations/${id}/notes`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function queryAIWorkspace(payload: {
  question: string;
  account_username?: string;
  investigation_id?: string;
}): Promise<AIWorkspaceQueryResponse> {
  return apiRequest<AIWorkspaceQueryResponse>("/ai-workspace/query", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
