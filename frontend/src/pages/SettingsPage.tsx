import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Shield, UserPlus, History } from "lucide-react";
import {
  createUser,
  fetchAuditLogs,
  fetchUsers,
  updateUser,
} from "../api/auth";
import { useAuth } from "../context/AuthContext";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { UserRole } from "../types/auth";

export function SettingsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const isAdmin = user?.role === "admin";

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("analyst");
  const [formMessage, setFormMessage] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: fetchUsers,
    enabled: isAdmin,
  });

  const auditQuery = useQuery({
    queryKey: ["admin-audit-logs"],
    queryFn: () => fetchAuditLogs(30, 0),
    enabled: isAdmin,
  });

  const createMutation = useMutation({
    mutationFn: createUser,
    onSuccess: () => {
      setEmail("");
      setUsername("");
      setFullName("");
      setPassword("");
      setFormError(null);
      setFormMessage("User account created and audited.");
      void queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
    onError: (err) => {
      setFormMessage(null);
      setFormError(err instanceof Error ? err.message : "Failed to create user.");
    },
  });

  const toggleActiveMutation = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      updateUser(id, { is_active: isActive }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
  });

  function handleCreateUser(e: FormEvent) {
    e.preventDefault();
    setFormMessage(null);
    setFormError(null);
    createMutation.mutate({ email, username, full_name: fullName, password, role });
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
          Access &amp; Governance
        </p>
        <h1 className="font-display text-3xl font-bold mt-1">Settings</h1>
      </div>

      {/* Current Session Profile */}
      <NeonCard className="p-6">
        <div className="flex items-center gap-3 mb-4">
          <Shield className="h-5 w-5 text-[#FF1685]" />
          <h2 className="font-heading text-xl font-bold uppercase tracking-wider">
            Current Operator Profile
          </h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div>
            <div className="text-xs text-[#6F6978] uppercase">Username</div>
            <div className="font-semibold text-[#F8F5FA] mt-0.5">{user?.username}</div>
          </div>
          <div>
            <div className="text-xs text-[#6F6978] uppercase">Email</div>
            <div className="text-[#A7A1AE] mt-0.5">{user?.email}</div>
          </div>
          <div>
            <div className="text-xs text-[#6F6978] uppercase">Assigned Role</div>
            <div className="text-[#FF5EB5] font-heading uppercase tracking-wider mt-0.5">
              {user?.role}
            </div>
          </div>
        </div>
      </NeonCard>

      {isAdmin ? (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Create User Form */}
            <NeonCard className="p-6 lg:col-span-5">
              <div className="flex items-center gap-2.5 mb-4">
                <UserPlus className="h-5 w-5 text-[#FF1685]" />
                <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
                  Provision Account
                </h2>
              </div>

              <form onSubmit={handleCreateUser} className="space-y-3">
                {formError && (
                  <div className="rounded border border-rose-500/50 bg-rose-500/10 p-2.5 text-xs text-rose-300">
                    {formError}
                  </div>
                )}
                {formMessage && (
                  <div className="rounded border border-cyan-400/45 bg-cyan-400/10 p-2.5 text-xs text-cyan-300">
                    {formMessage}
                  </div>
                )}

                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Full name"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm"
                />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Email address"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Username"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm"
                />
                <input
                  type="password"
                  required
                  minLength={10}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Password (min 10 chars)"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm"
                />
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as UserRole)}
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-sm"
                >
                  <option value="analyst">SOC Analyst</option>
                  <option value="admin">Administrator</option>
                </select>

                <CyberButton
                  type="submit"
                  size="sm"
                  disabled={createMutation.isPending}
                  className="w-full"
                >
                  {createMutation.isPending ? "Creating..." : "Create User"}
                </CyberButton>
              </form>
            </NeonCard>

            {/* User List */}
            <NeonCard className="p-6 lg:col-span-7 overflow-x-auto">
              <h2 className="font-heading text-lg font-bold uppercase tracking-wider mb-4">
                Platform Users
              </h2>
              {usersQuery.isLoading ? (
                <p className="text-sm text-[#A7A1AE]">Loading accounts...</p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-white/10 text-xs font-heading uppercase tracking-wider text-[#A7A1AE]">
                      <th className="py-2 pr-3">Username</th>
                      <th className="py-2 pr-3">Role</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {usersQuery.data?.map((u) => (
                      <tr key={u.id}>
                        <td className="py-2.5 pr-3">
                          <div className="font-medium text-[#F8F5FA]">{u.username}</div>
                          <div className="text-xs text-[#6F6978]">{u.email}</div>
                        </td>
                        <td className="py-2.5 pr-3 uppercase font-heading text-xs text-[#FF5EB5]">
                          {u.role}
                        </td>
                        <td className="py-2.5 pr-3 text-xs">
                          {u.is_active ? (
                            <span className="text-cyan-300">Active</span>
                          ) : (
                            <span className="text-rose-400">Disabled</span>
                          )}
                        </td>
                        <td className="py-2.5 text-right">
                          {u.id !== user?.id && (
                            <button
                              type="button"
                              onClick={() =>
                                toggleActiveMutation.mutate({
                                  id: u.id,
                                  isActive: !u.is_active,
                                })
                              }
                              className="px-2.5 py-1 rounded border border-white/15 text-xs hover:border-[#FF1685] cursor-pointer"
                            >
                              {u.is_active ? "Disable" : "Enable"}
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </NeonCard>
          </div>

          {/* Audit History */}
          <NeonCard className="p-6 overflow-x-auto">
            <div className="flex items-center gap-2.5 mb-4">
              <History className="h-5 w-5 text-[#FF1685]" />
              <h2 className="font-heading text-lg font-bold uppercase tracking-wider">
                Immutable Audit History
              </h2>
            </div>
            {auditQuery.isLoading ? (
              <p className="text-sm text-[#A7A1AE]">Loading audit trail...</p>
            ) : (
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-white/10 font-heading uppercase tracking-wider text-[#A7A1AE]">
                    <th className="py-2 pr-3">Timestamp</th>
                    <th className="py-2 pr-3">Actor</th>
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Target</th>
                    <th className="py-2">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {auditQuery.data?.items.map((entry) => (
                    <tr key={entry.id}>
                      <td className="py-2 pr-3 text-[#A7A1AE]">
                        {new Date(entry.created_at).toLocaleString()}
                      </td>
                      <td className="py-2 pr-3 text-[#F8F5FA]">
                        {entry.actor_username ?? "system"}
                      </td>
                      <td className="py-2 pr-3 font-mono text-[#FF5EB5]">{entry.action}</td>
                      <td className="py-2 pr-3 text-[#A7A1AE]">
                        {entry.target_type}
                        {entry.target_id ? `:${entry.target_id.slice(0, 8)}` : ""}
                      </td>
                      <td className="py-2 uppercase font-heading">{entry.outcome}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </NeonCard>
        </>
      ) : (
        <NeonCard className="p-6 text-sm text-[#A7A1AE]">
          User provisioning and audit log administration require the{" "}
          <span className="text-[#FF5EB5]">admin</span> role.
        </NeonCard>
      )}
    </div>
  );
}
