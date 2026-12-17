export interface DashboardKPIs {
  total_events: number;
  suspicious_events: number;
  critical_alerts: number;
  high_risk_accounts: number;
  open_investigations: number;
  cases_awaiting_review: number;
  total_cases: number;
  memory_references_count: number;
}

export interface DashboardOverviewResponse {
  kpis: DashboardKPIs;
  risk_distribution: Array<{ severity: string; count: number }>;
  activity_trends: Array<{
    bucket: string;
    events: number;
    suspicious: number;
    alerts: number;
  }>;
  high_priority_investigations: Array<{
    id: string;
    title: string;
    username: string;
    status: string;
    risk_score: number;
    analyst_verdict: string;
    hindsight_available: boolean;
  }>;
  recent_alerts: Array<{
    id: string;
    username: string;
    rule_name: string;
    severity: string;
    risk_score: number;
    detected_at: string;
  }>;
  memory_activity: Array<{
    id: string;
    direction: string;
    category: string;
    bank: string;
    status: string;
    preview: string;
    created_at: string;
  }>;
  recent_analyst_actions: Array<{
    id: string;
    actor: string;
    action: string;
    target_type: string;
    outcome: string;
    created_at: string;
  }>;
}
