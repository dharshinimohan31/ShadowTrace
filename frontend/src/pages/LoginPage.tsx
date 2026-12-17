import { useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, KeyRound, ShieldAlert, UserPlus } from "lucide-react";
import { bootstrapAdmin, fetchBootstrapStatus } from "../api/auth";
import { useAuth } from "../context/AuthContext";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";

export function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo =
    (location.state as { from?: string } | null)?.from ?? "/app/overview";

  const [needsBootstrap, setNeedsBootstrap] = useState<boolean>(false);
  const [checkingBootstrap, setCheckingBootstrap] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Login fields
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");

  // Bootstrap admin fields (shown only when database has 0 users)
  const [adminEmail, setAdminEmail] = useState("");
  const [adminUsername, setAdminUsername] = useState("");
  const [adminFullName, setAdminFullName] = useState("");
  const [adminPassword, setAdminPassword] = useState("");

  useEffect(() => {
    if (isAuthenticated) {
      navigate(redirectTo, { replace: true });
    }
  }, [isAuthenticated, navigate, redirectTo]);

  useEffect(() => {
    let active = true;
    fetchBootstrapStatus()
      .then((res) => {
        if (active) setNeedsBootstrap(res.needs_bootstrap);
      })
      .catch(() => {
        if (active) setNeedsBootstrap(false);
      })
      .finally(() => {
        if (active) setCheckingBootstrap(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleLoginSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!identifier.trim() || !password) {
      setError("Enter both username/email and password.");
      return;
    }
    setSubmitting(true);
    try {
      await login({ username_or_email: identifier.trim(), password });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleBootstrapSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (adminPassword.length < 10) {
      setError("Administrator password must be at least 10 characters.");
      return;
    }
    setSubmitting(true);
    try {
      await bootstrapAdmin({
        email: adminEmail.trim(),
        username: adminUsername.trim(),
        full_name: adminFullName.trim(),
        password: adminPassword,
      });
      await login({ username_or_email: adminUsername.trim(), password: adminPassword });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to initialize administrator.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#050509] text-[#F8F5FA] flex flex-col justify-center items-center p-4 relative overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-1/2 -translate-x-1/2 w-[700px] h-[420px] rounded-full bg-[#FF1685]/14 blur-[140px]"
      />
      <div className="w-full max-w-md relative z-10 space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg border border-[#FF1685] bg-[#FF1685]/15 flex items-center justify-center shadow-[0_0_20px_rgba(255,22,133,0.45)]">
              <ShieldAlert className="h-5 w-5 text-[#FF5EB5]" />
            </div>
            <span className="font-display text-2xl font-extrabold tracking-[0.2em]">
              SHADOW<span className="text-[#FF1685]">TRACE</span>
            </span>
          </Link>
          <p className="text-xs font-heading uppercase tracking-[0.26em] text-[#A7A1AE]">
            {needsBootstrap
              ? "Initial SOC Administrator Setup"
              : "Authenticated SOC Intelligence Access"}
          </p>
        </div>

        <NeonCard beveled className="p-7">
          {checkingBootstrap ? (
            <div className="py-8 text-center text-sm text-[#A7A1AE]">
              Checking authentication state...
            </div>
          ) : needsBootstrap ? (
            <form onSubmit={handleBootstrapSubmit} className="space-y-4">
              <div className="flex items-center gap-2 text-xs font-heading uppercase tracking-wider text-[#FF5EB5]">
                <UserPlus className="h-4 w-4" />
                First-Run Administrator Bootstrap
              </div>
              <p className="text-xs text-[#A7A1AE]">
                No accounts exist yet in PostgreSQL. Create the initial SOC Administrator
                account to unlock ShadowTrace.
              </p>

              {error && (
                <div className="rounded-lg border border-rose-500/50 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={adminFullName}
                  onChange={(e) => setAdminFullName(e.target.value)}
                  placeholder="SOC Lead"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <div>
                <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                  Email
                </label>
                <input
                  type="email"
                  required
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                  placeholder="admin@shadowtrace.local"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <div>
                <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                  Username
                </label>
                <input
                  type="text"
                  required
                  value={adminUsername}
                  onChange={(e) => setAdminUsername(e.target.value)}
                  placeholder="soc_admin"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <div>
                <label className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1">
                  Password (min 10 chars)
                </label>
                <input
                  type="password"
                  required
                  minLength={10}
                  value={adminPassword}
                  onChange={(e) => setAdminPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <CyberButton
                type="submit"
                variant="primary"
                size="md"
                disabled={submitting}
                className="w-full"
              >
                {submitting ? "Initializing..." : "Create Administrator & Enter"}
                <ArrowRight className="h-4 w-4" />
              </CyberButton>
            </form>
          ) : (
            <form onSubmit={handleLoginSubmit} className="space-y-4">
              <div className="flex items-center gap-2 text-xs font-heading uppercase tracking-wider text-[#FF5EB5]">
                <KeyRound className="h-4 w-4" />
                Analyst / Admin Sign In
              </div>

              {error && (
                <div className="rounded-lg border border-rose-500/50 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
                  {error}
                </div>
              )}

              <div>
                <label
                  htmlFor="login-identifier"
                  className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1"
                >
                  Username or Email
                </label>
                <input
                  id="login-identifier"
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="username or email"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2.5 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block text-xs font-heading uppercase tracking-wider text-[#A7A1AE] mb-1"
                >
                  Password
                </label>
                <input
                  id="login-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full rounded-lg border border-white/15 bg-[#07070D] px-3.5 py-2.5 text-sm text-[#F8F5FA] focus:outline-none focus:border-[#FF1685]"
                />
              </div>

              <CyberButton
                type="submit"
                variant="primary"
                size="md"
                disabled={submitting}
                className="w-full"
              >
                {submitting ? "Authenticating..." : "Sign In to SOC"}
                <ArrowRight className="h-4 w-4" />
              </CyberButton>
            </form>
          )}
        </NeonCard>

        <div className="text-center">
          <Link
            to="/"
            className="text-xs font-heading uppercase tracking-[0.2em] text-[#A7A1AE] hover:text-[#FF5EB5]"
          >
            ← Return to Public Overview
          </Link>
        </div>
      </div>
    </div>
  );
}
