import { apiRequest } from "./client";
import type {
  BootstrapAdminPayload,
  CreateUserPayload,
  LoginPayload,
  LoginResponse,
  PaginatedAuditLogs,
  UpdateUserPayload,
  UserPublic,
} from "../types/auth";

export function fetchBootstrapStatus(): Promise<{ needs_bootstrap: boolean }> {
  return apiRequest<{ needs_bootstrap: boolean }>("/auth/bootstrap-status");
}

export function bootstrapAdmin(payload: BootstrapAdminPayload): Promise<UserPublic> {
  return apiRequest<UserPublic>("/auth/bootstrap", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginRequest(payload: LoginPayload): Promise<LoginResponse> {
  return apiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logoutRequest(): Promise<void> {
  return apiRequest<void>("/auth/logout", {
    method: "POST",
  });
}

export function fetchCurrentUser(): Promise<UserPublic> {
  return apiRequest<UserPublic>("/auth/me");
}

export function fetchUsers(): Promise<UserPublic[]> {
  return apiRequest<UserPublic[]>("/users");
}

export function createUser(payload: CreateUserPayload): Promise<UserPublic> {
  return apiRequest<UserPublic>("/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateUser(
  userId: string,
  payload: UpdateUserPayload
): Promise<UserPublic> {
  return apiRequest<UserPublic>(`/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchAuditLogs(limit = 50, offset = 0): Promise<PaginatedAuditLogs> {
  return apiRequest<PaginatedAuditLogs>(`/audit-logs?limit=${limit}&offset=${offset}`);
}
