export interface GraphNodeData {
  id: string;
  node_type: string;
  label: string;
  risk_score: number;
  severity: string;
  metadata: Record<string, unknown>;
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  relationship_type: string;
  evidence_type: string;
  confidence: number;
  description: string;
  evidence_event_ids: string[];
  evidence_alert_ids: string[];
}

export interface IncidentCluster {
  cluster_id: string;
  accounts: string[];
  shared_indicators: string[];
  max_risk_score: number;
  relationship_count: number;
  summary: string;
}

export interface ThreatGraphResponse {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  clusters: IncidentCluster[];
}

export interface CorrelationRunResponse {
  events_analyzed: number;
  alerts_analyzed: number;
  total_relationships: number;
  new_relationships_created: number;
  clusters_detected: number;
}
