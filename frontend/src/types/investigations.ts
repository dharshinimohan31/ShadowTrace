export interface InvestigationSummaryItem {
  id: string;
  title: string;
  status: string;
  primary_account_id: string;
  username: string;
  risk_score: number;
  evidence_confidence: number;
  analyst_verdict: string;
  ai_available: boolean;
  hindsight_available: boolean;
  created_at: string;
  updated_at: string;
}

export interface InvestigationFindingItem {
  id: string;
  finding_type: string;
  title: string;
  content: Record<string, unknown>;
  evidence_refs: string[];
  created_at: string;
}

export interface AnalystFeedbackItem {
  id: string;
  verdict: string;
  correction_notes: string;
  retain_to_hindsight: boolean;
  retained_provenance_id: string | null;
  retention_status: string;
  created_at: string;
}

export interface InvestigationDetail {
  id: string;
  title: string;
  status: string;
  primary_account_id: string;
  username: string;
  privilege_tier: string;
  risk_score: number;
  evidence_confidence: number;
  analyst_verdict: string;
  summary: string;
  ai_available: boolean;
  hindsight_available: boolean;
  analyst_notes: string | null;
  associated_devices: Array<Record<string, unknown>>;
  associated_ips: Array<Record<string, unknown>>;
  event_timeline: Array<Record<string, unknown>>;
  triggered_alerts: Array<Record<string, unknown>>;
  recalled_memories: Array<Record<string, unknown>>;
  related_incidents: Array<Record<string, unknown>>;
  findings: InvestigationFindingItem[];
  feedback_entries: AnalystFeedbackItem[];
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface AIWorkspaceQueryResponse {
  question: string;
  answer_mode: "cyber_llm" | "deterministic_fallback";
  llm_available: boolean;
  hindsight_available: boolean;
  answer_summary: string;
  observed_facts: string[];
  memory_context: Array<{
    fact_id: string;
    text: string;
    type: string;
    context?: string | null;
  }>;
  evidence_references: string[];
  recommended_next_steps: string[];
  uncertainty: string[];
}
