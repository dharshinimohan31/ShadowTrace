import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  AlertTriangle,
  Brain,
  Briefcase,
  Database,
  Search,
  ShieldAlert,
  UserCheck,
} from "lucide-react";
import { fetchDashboardOverview } from "../api/dashboard";
import { useHealthQuery } from "../api/health";
import { NeonCard } from "../components/ui/NeonCard";
import { StatusBadge } from "../components/ui/StatusBadge";

export function OverviewDashboardPage() {
  const overviewQuery = useQuery({
    queryKey: ["dashboard-overview"],
    queryFn: fetchDashboardOverview,
    refetchInterval: 20_000,
  });

  const healthQuery = useHealthQuery();
  const data = overviewQuery.data;

  const kpiCards = data
    ? [
        { label: "Total Events", value: data.kpis.total_events, icon: Database },
        { label: "Suspicious Events", value: data.kpis.suspicious_events, icon: AlertTriangle },
        { label: "Critical Alerts", value: data.kpis.critical_alerts, icon: ShieldAlert },
        { label: "High-Risk Accounts", value: data.kpis.high_risk_accounts, icon: UserCheck },
        { label: "Open Investigations", value: data.kpis.open_investigations, icon: Search },
        { label: "Cases Awaiting Review", value: data.kpis.cases_awaiting_review, icon: Briefcase },
        { label: "Hindsight Memories", value: data.kpis.memory_references_count, icon: Brain },
        {
          label: "Service Health",
          value: healthQuery.data?.status.toUpperCase() ?? "CHECKING",
          icon: Activity,
        },
      ]
    : [];

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
            Live SOC Telemetry
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">Overview Dashboard</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          {healthQuery.data &&
            Object.entries(healthQuery.data.subsystems).map(([key, sub]) => (
              <StatusBadge key={key} status={sub.status} label={`${sub.name}: ${sub.status}`} />
            ))}
        </div>
      </div>

      {overviewQuery.isLoading ? (
        <NeonCard className="p-8 text-sm text-[#A7A1AE]">
          Loading PostgreSQL SOC telemetry...
        </NeonCard>
      ) : overviewQuery.isError ? (
        <NeonCard className="p-8 text-sm text-rose-300 border-rose-500/40">
          Failed to load dashboard metrics from backend.
        </NeonCard>
      ) : data ? (
        <>
          {/* KPI Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {kpiCards.map(({ label, value, icon: Icon }) => (
              <NeonCard key={label} className="p-4 space-y-1.5">
                <div className="flex items-center justify-between text-xs font-heading uppercase tracking-wider text-[#A7A1AE]">
                  <span>{label}</span>
                  <Icon className="h-4 w-4 text-[#FF1685]" />
                </div>
                <div className="font-condensed text-3xl font-extrabold text-[#F8F5FA]">
                  {value}
                </div>
              </NeonCard>
            ))}
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <NeonCard className="p-5 lg:col-span-7 space-y-3">
              <h2 className="font-heading text-base font-bold uppercase tracking-wider">
                Event Volume &amp; Detection Trends
              </h2>
              {data.activity_trends.length === 0 ? (
                <p className="text-xs text-[#6F6978] py-16 text-center">
                  Ingest security events to visualize daily event and alert trends.
                </p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 600, height: 256 }}>
                    <AreaChart data={data.activity_trends}>
                      <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                      <XAxis dataKey="bucket" stroke="#A7A1AE" fontSize={11} />
                      <YAxis stroke="#A7A1AE" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0A0A12",
                          border: "1px solid rgba(255,22,133,0.4)",
                          color: "#F8F5FA",
                          fontSize: "12px",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="events"
                        stroke="#8A43FF"
                        fill="rgba(138, 67, 255, 0.2)"
                      />
                      <Area
                        type="monotone"
                        dataKey="suspicious"
                        stroke="#FF1685"
                        fill="rgba(255, 22, 133, 0.25)"
                      />
                      <Area
                        type="monotone"
                        dataKey="alerts"
                        stroke="#22D3EE"
                        fill="rgba(34, 211, 238, 0.15)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </NeonCard>

            <NeonCard className="p-5 lg:col-span-5 space-y-3">
              <h2 className="font-heading text-base font-bold uppercase tracking-wider">
                Alert Risk Distribution
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 420, height: 256 }}>
                  <BarChart data={data.risk_distribution}>
                    <CartesianGrid stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="severity" stroke="#A7A1AE" fontSize={11} />
                    <YAxis stroke="#A7A1AE" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0A0A12",
                        border: "1px solid rgba(255,22,133,0.4)",
                        color: "#F8F5FA",
                        fontSize: "12px",
                      }}
                    />
                    <Bar dataKey="count" fill="#FF1685" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </NeonCard>
          </div>

          {/* Priority Investigations, Memory Activity, Analyst Actions */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <NeonCard className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-heading text-base font-bold uppercase tracking-wider">
                  High-Priority Investigations
                </h2>
                <Link to="/app/investigations" className="text-xs text-[#FF5EB5] hover:underline">
                  View all
                </Link>
              </div>
              {data.high_priority_investigations.length === 0 ? (
                <p className="text-xs text-[#6F6978]">No investigations created yet.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.high_priority_investigations.map((inv) => (
                    <div
                      key={inv.id}
                      className="rounded border border-white/10 bg-[#07070D] p-3 flex justify-between items-center"
                    >
                      <div>
                        <div className="font-semibold text-[#F8F5FA]">{inv.username}</div>
                        <div className="text-[11px] text-[#A7A1AE] uppercase">{inv.status}</div>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-[#FF1685]/20 text-[#FF5EB5] font-heading">
                        Risk {inv.risk_score}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </NeonCard>

            <NeonCard className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-heading text-base font-bold uppercase tracking-wider">
                  Memory Activity
                </h2>
                <Link to="/app/memory" className="text-xs text-[#FF5EB5] hover:underline">
                  Memory Lab
                </Link>
              </div>
              {data.memory_activity.length === 0 ? (
                <p className="text-xs text-[#6F6978]">No Hindsight activity recorded yet.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.memory_activity.map((m) => (
                    <div key={m.id} className="rounded border border-white/10 bg-[#07070D] p-2.5">
                      <div className="flex justify-between text-[10px] uppercase text-[#FF5EB5]">
                        <span>
                          {m.direction} • {m.category}
                        </span>
                        <span className="text-cyan-300">{m.status}</span>
                      </div>
                      <p className="text-[#A7A1AE] mt-1 line-clamp-2">{m.preview}</p>
                    </div>
                  ))}
                </div>
              )}
            </NeonCard>

            <NeonCard className="p-5 space-y-3">
              <h2 className="font-heading text-base font-bold uppercase tracking-wider">
                Recent Analyst Actions
              </h2>
              {data.recent_analyst_actions.length === 0 ? (
                <p className="text-xs text-[#6F6978]">No audited actions yet.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.recent_analyst_actions.map((act) => (
                    <div
                      key={act.id}
                      className="border-l-2 border-[#8A43FF]/60 pl-2.5 text-[#A7A1AE]"
                    >
                      <div className="font-mono text-[#F8F5FA]">{act.action}</div>
                      <div className="text-[11px] text-[#6F6978]">
                        {act.actor} • {new Date(act.created_at).toLocaleString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </NeonCard>
          </div>
        </>
      ) : null}
    </div>
  );
}
