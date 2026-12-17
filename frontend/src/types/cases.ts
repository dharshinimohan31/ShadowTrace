export type CaseStatus =
  | "new"
  | "investigating"
  | "awaiting_review"
  | "confirmed"
  | "false_positive"
  | "resolved"
  | "closed";

export type CaseSeverity = "low" | "medium" | "high" | "critical";
export type CasePriority = "p1" | "p2" | "p3" | "p4";

export interface EvidenceItemResponse {
  id: string;
  evidence_type: string;
  reference_id: string | null;
  summary: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface CaseDetailResponse {
  id: string;
  case_number: string;
  title: string;
  description: string;
  status: CaseStatus | string;
  severity: CaseSeverity | string;
  priority: CasePriority | string;
  assigned_to: string | null;
  assigned_username: string | null;
  hypotheses: string[];
  analyst_findings: string[];
  remediation_notes: string | null;
  resolution_summary: string | null;
  attached_investigations: Array<{
    id: string;
    title: string;
    username: string;
    status: string;
    risk_score: number;
    analyst_verdict: string;
  }>;
  evidence_items: EvidenceItemResponse[];
  audit_history: Array<{
    id: string;
    action: string;
    actor_username: string | null;
    details: Record<string, unknown>;
    created_at: string;
  }>;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}
