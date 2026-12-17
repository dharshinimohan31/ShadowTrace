export interface MemoryStatusResponse {
  mode: string;
  base_url: string;
  hindsight_available: boolean;
  version: string | null;
  error_detail: string | null;
  banks: string[];
  provenance_counts: Record<string, number>;
  category_counts: Record<string, number>;
}

export interface MemoryProvenanceItem {
  id: string;
  investigation_id: string | null;
  account_id: string | null;
  hindsight_bank_id: string;
  hindsight_fact_id: string | null;
  memory_category: string;
  memory_type: string;
  direction: string;
  content_text: string;
  context_label: string | null;
  tags: string[];
  entities: unknown[];
  occurred_start: string | null;
  occurred_end: string | null;
  relevance_score: number | null;
  influence_note: string | null;
  retention_status: string;
  error_detail: string | null;
  superseded_by_id: string | null;
  created_at: string;
}

export interface PaginatedProvenance {
  items: MemoryProvenanceItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface MemoryReflectResponse {
  hindsight_available: boolean;
  bank_id: string;
  text: string | null;
  based_on: unknown;
  error_detail: string | null;
}
