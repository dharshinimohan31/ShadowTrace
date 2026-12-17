export type UserRole = "analyst" | "admin";

export interface UserPublic {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: UserRole | string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface LoginPayload {
  username_or_email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: "bearer";
  expires_at: string;
  user: UserPublic;
}

export interface BootstrapAdminPayload {
  email: string;
  username: string;
  full_name: string;
  password: string;
}

export interface CreateUserPayload {
  email: string;
  username: string;
  full_name: string;
  password: string;
  role: UserRole;
}

export interface UpdateUserPayload {
  role?: UserRole;
  is_active?: boolean;
  full_name?: string;
}

export interface AuditLogEntry {
  id: string;
  actor_user_id: string | null;
  actor_username: string | null;
  action: string;
  target_type: string;
  target_id: string | null;
  outcome: string;
  ip_address: string | null;
  details: Record<string, unknown>;
  notes: string | null;
  created_at: string;
}

export interface PaginatedAuditLogs {
  items: AuditLogEntry[];
  total: number;
  limit: number;
  offset: number;
}
