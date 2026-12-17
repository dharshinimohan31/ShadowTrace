import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Network, RefreshCw, Search, ShieldAlert } from "lucide-react";
import { fetchThreatGraph, runCorrelationEngine } from "../api/correlation";
import { CyberButton } from "../components/ui/CyberButton";
import { NeonCard } from "../components/ui/NeonCard";
import type { GraphEdgeData, GraphNodeData } from "../types/correlation";

const NODE_COLORS: Record<string, { border: string; bg: string }> = {
  account: { border: "#FF1685", bg: "rgba(255, 22, 133, 0.16)" },
  ip: { border: "#8A43FF", bg: "rgba(138, 67, 255, 0.16)" },
  device: { border: "#FF5EB5", bg: "rgba(255, 94, 181, 0.12)" },
  resource: { border: "#22D3EE", bg: "rgba(34, 211, 238, 0.12)" },
  alert: { border: "#FF2A6D", bg: "rgba(255, 42, 109, 0.18)" },
  location: { border: "#F59E0B", bg: "rgba(245, 158, 11, 0.12)" },
};

const LANE_X: Record<string, number> = {
  account: 80,
  device: 360,
  ip: 640,
  location: 920,
  resource: 360,
  alert: 640,
};

export function ThreatGraphPage() {
  const queryClient = useQueryClient();
  const [accountFilter, setAccountFilter] = useState("");
  const [minSeverity, setMinSeverity] = useState("");
  const [selectedNode, setSelectedNode] = useState<GraphNodeData | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdgeData | null>(null);

  const graphQuery = useQuery({
    queryKey: ["threat-graph", minSeverity, accountFilter],
    queryFn: () =>
      fetchThreatGraph({
        min_severity: minSeverity || undefined,
        account: accountFilter || undefined,
      }),
  });

  const runMutation = useMutation({
    mutationFn: runCorrelationEngine,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["threat-graph"] });
    },
  });

  const { flowNodes, flowEdges } = useMemo(() => {
    const rawNodes = graphQuery.data?.nodes ?? [];
    const rawEdges = graphQuery.data?.edges ?? [];
    const laneCounters: Record<string, number> = {};

    const nodes: Node[] = rawNodes.map((n) => {
      const idx = laneCounters[n.node_type] ?? 0;
      laneCounters[n.node_type] = idx + 1;
      const palette = NODE_COLORS[n.node_type] ?? {
        border: "#FF1685",
        bg: "rgba(16,16,25,0.9)",
      };
      const baseX = LANE_X[n.node_type] ?? 220;
      const yOffset = n.node_type === "resource" || n.node_type === "alert" ? 360 : 60;

      return {
        id: n.id,
        position: { x: baseX + (idx % 2) * 180, y: yOffset + Math.floor(idx / 2) * 105 },
        data: {
          label: `${n.node_type.toUpperCase()}: ${n.label}${
            n.risk_score > 0 ? ` [${n.risk_score}]` : ""
          }`,
        },
        style: {
          background: palette.bg,
          color: "#F8F5FA",
          border: `1px solid ${palette.border}`,
          borderRadius: "10px",
          padding: "8px 12px",
          fontSize: "11px",
          fontWeight: 600,
          boxShadow: `0 0 18px ${palette.border}40`,
        },
      };
    });

    const edges: Edge[] = rawEdges.map((e) => {
      const isCrossAccount =
        e.relationship_type === "shared_ip" ||
        e.relationship_type === "shared_device" ||
        e.relationship_type === "shared_resource_access" ||
        e.relationship_type === "repeated_suspicious_sequence";

      return {
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.relationship_type,
        animated: isCrossAccount,
        style: {
          stroke: isCrossAccount ? "#FF1685" : "#8A43FF",
          strokeWidth: isCrossAccount ? 2.2 : 1.3,
        },
        labelStyle: { fill: "#A7A1AE", fontSize: 10 },
        labelBgStyle: { fill: "#050509", fillOpacity: 0.85 },
      };
    });

    return { flowNodes: nodes, flowEdges: edges };
  }, [graphQuery.data]);

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-heading uppercase tracking-[0.25em] text-[#FF5EB5]">
            Evidence-Backed Correlation
          </p>
          <h1 className="font-display text-3xl font-bold mt-1">
            Threat Intelligence Graph
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative">
            <Search className="h-3.5 w-3.5 text-[#6F6978] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={accountFilter}
              onChange={(e) => setAccountFilter(e.target.value)}
              placeholder="Filter account, IP, device..."
              className="rounded-lg border border-white/15 bg-[#07070D] pl-8 pr-3 py-2 text-xs text-[#F8F5FA]"
            />
          </div>

          <select
            aria-label="Minimum severity filter"
            value={minSeverity}
            onChange={(e) => setMinSeverity(e.target.value)}
            className="rounded-lg border border-white/15 bg-[#07070D] px-3 py-2 text-xs text-[#F8F5FA]"
          >
            <option value="">All Severities</option>
            <option value="medium">Medium+</option>
            <option value="high">High+</option>
            <option value="critical">Critical</option>
          </select>

          <CyberButton
            variant="primary"
            size="sm"
            disabled={runMutation.isPending}
            onClick={() => runMutation.mutate()}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${runMutation.isPending ? "animate-spin" : ""}`} />
            Rebuild Correlation
          </CyberButton>
        </div>
      </div>

      {/* Incident Clusters Strip */}
      {graphQuery.data && graphQuery.data.clusters.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {graphQuery.data.clusters.map((cluster) => (
            <NeonCard key={cluster.cluster_id} beveled className="p-4 space-y-1.5">
              <div className="flex items-center justify-between text-xs font-heading uppercase">
                <span className="text-[#FF5EB5] font-bold">{cluster.cluster_id}</span>
                <span className="text-rose-300">Max Risk {cluster.max_risk_score}</span>
              </div>
              <p className="text-xs text-[#F8F5FA]">{cluster.summary}</p>
              <div className="text-[11px] text-[#A7A1AE]">
                Accounts: {cluster.accounts.join(", ")} • Indicators:{" "}
                {cluster.shared_indicators.join(", ")}
              </div>
            </NeonCard>
          ))}
        </div>
      )}

      {/* Graph Canvas + Evidence Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <NeonCard className="lg:col-span-8 h-[540px] relative">
          {graphQuery.isLoading ? (
            <div className="h-full flex items-center justify-center text-sm text-[#A7A1AE]">
              Loading correlation graph...
            </div>
          ) : flowNodes.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-2">
              <Network className="h-8 w-8 text-[#FF1685]" />
              <p className="text-sm text-[#A7A1AE]">
                No correlated relationships yet. Ingest events, run detection, and click Rebuild
                Correlation.
              </p>
            </div>
          ) : (
            <ReactFlow
              nodes={flowNodes}
              edges={flowEdges}
              fitView
              onNodeClick={(_evt, node) => {
                const found = graphQuery.data?.nodes.find((n) => n.id === node.id) ?? null;
                setSelectedNode(found);
                setSelectedEdge(null);
              }}
              onEdgeClick={(_evt, edge) => {
                const found = graphQuery.data?.edges.find((e) => e.id === edge.id) ?? null;
                setSelectedEdge(found);
                setSelectedNode(null);
              }}
            >
              <Background color="rgba(255, 22, 133, 0.14)" gap={24} />
              <Controls />
              <MiniMap
                nodeColor={() => "#FF1685"}
                maskColor="rgba(5, 5, 9, 0.8)"
                style={{ backgroundColor: "#0A0A12" }}
              />
            </ReactFlow>
          )}
        </NeonCard>

        <NeonCard className="lg:col-span-4 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-[#FF1685]" />
            <h2 className="font-heading text-base font-bold uppercase tracking-wider">
              Graph Evidence Inspector
            </h2>
          </div>

          {selectedNode ? (
            <div className="space-y-3 text-xs">
              <div className="text-[#FF5EB5] font-heading uppercase">{selectedNode.node_type}</div>
              <div className="text-base font-bold text-[#F8F5FA]">{selectedNode.label}</div>
              <div className="text-[#A7A1AE]">
                Risk Score: <strong className="text-[#F8F5FA]">{selectedNode.risk_score}</strong> •
                Severity: <strong className="uppercase">{selectedNode.severity}</strong>
              </div>
              {selectedNode.node_type === "account" && (
                <Link
                  to="/app/investigations"
                  className="inline-block text-[#FF5EB5] underline hover:text-white"
                >
                  Open Investigation Workspace →
                </Link>
              )}
            </div>
          ) : selectedEdge ? (
            <div className="space-y-3 text-xs">
              <div className="text-[#FF5EB5] font-heading uppercase">
                {selectedEdge.relationship_type}
              </div>
              <div className="text-[#F8F5FA] leading-relaxed">{selectedEdge.description}</div>
              <div className="text-[#A7A1AE]">
                Basis: <strong className="text-cyan-300">{selectedEdge.evidence_type}</strong> •
                Confidence: {Math.round(selectedEdge.confidence * 100)}%
              </div>
              <div className="text-[#6F6978]">
                Supporting Events: {selectedEdge.evidence_event_ids.length} • Alerts:{" "}
                {selectedEdge.evidence_alert_ids.length}
              </div>
            </div>
          ) : (
            <p className="text-xs text-[#6F6978]">
              Click any node or neon connection line to inspect underlying event/alert evidence and
              relationship provenance.
            </p>
          )}
        </NeonCard>
      </div>
    </div>
  );
}
