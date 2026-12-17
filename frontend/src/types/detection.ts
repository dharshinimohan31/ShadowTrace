export type SeverityLevel = "low" | "medium" | "high" | "critical";

export interface AlertItem {
  id: string;
  rule_id: string;
  rule_name: string;
  severity: SeverityLevel | string;
  risk_score: number;
  evidence_confidence: number;
  score_breakdown: {
    base_indicator_points?: number;
    frequency_points?: number;
    novelty_points?: number;
    account_sensitivity_points?: number;
    corroboration_points?: number;
    final_risk_score?: number;
    evidence_confidence?: number;
    explanation?: string;
  };
  risk_indicators: string[];
  triggering_event_ids: string[];
  account_id: string;
  username: string;
  privilege_tier: string;
  reason: string;
  status: string;
  analyst_verdict: string;
  detected_at: string;
}

export interface PaginatedAlerts {
  items: AlertItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface DetectionRunResponse {
  events_evaluated: number;
  accounts_evaluated: number;
  rules_triggered: number;
  new_alerts_created: number;
  duplicate_alerts_skipped: number;
  alerts: AlertItem[];
}
