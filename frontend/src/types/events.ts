export interface InvalidRowSample {
  row_number: number;
  reason: string;
  raw_preview: string;
}

export interface DatasetImportResponse {
  dataset_id: string;
  filename: string;
  file_format: string;
  file_sha256: string;
  total_rows: number;
  inserted_rows: number;
  duplicate_rows: number;
  invalid_rows: number;
  is_synthetic: boolean;
  invalid_row_samples: InvalidRowSample[];
  created_at: string;
}

export interface SecurityEventItem {
  id: string;
  dataset_id: string | null;
  event_timestamp: string;
  event_type: string;
  outcome: string;
  source_system: string;
  is_synthetic: boolean;
  account: {
    id: string;
    username: string;
    department: string | null;
    privilege_tier: string;
    sensitivity_score: number;
  };
  device: {
    id: string;
    fingerprint: string;
    os_name: string | null;
    browser: string | null;
    is_managed: boolean;
  } | null;
  ip_address: {
    id: string;
    ip: string;
    country: string | null;
    city: string | null;
    latitude: number | null;
    longitude: number | null;
    is_vpn_or_tor: boolean;
  } | null;
  resource: {
    id: string;
    name: string;
    category: string;
    sensitivity_level: string;
  } | null;
  normalized_details: Record<string, unknown>;
}

export interface PaginatedSecurityEvents {
  items: SecurityEventItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface ImportHistoryItem {
  id: string;
  filename: string;
  file_format: string;
  total_rows: number;
  inserted_rows: number;
  duplicate_rows: number;
  invalid_rows: number;
  is_synthetic: boolean;
  created_at: string;
}
