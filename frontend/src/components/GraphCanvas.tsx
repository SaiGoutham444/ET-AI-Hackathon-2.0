import { useMemo } from "react";
import ReactFlow, { Background, Controls, MiniMap, Node, Edge } from "reactflow";

type Props = {
  nodes: any[];
  edges: any[];
  height?: number;
  onNodeClick?: (id: string) => void;
};

const TYPE_COLORS: Record<string, string> = {
  Asset: "#22d3ee",
  Incident: "#ef4444",
  SOP: "#8b5cf6",
  Regulation: "#f59e0b",
  Document: "#94a3b8",
  Person: "#10b981",
};

export default function GraphCanvas({ nodes, edges, height = 560, onNodeClick }: Props) {
  const rfNodes: Node[] = useMemo(() => {
    if (!nodes?.length) return [];
    // simple circular layout
    const r = Math.max(220, 30 * Math.sqrt(nodes.length) + 100);
    const cx = 450;
    const cy = height / 2;
    return nodes.map((n, i) => {
      const angle = (i / nodes.length) * Math.PI * 2;
      const type = n.type || "Document";
      const color = TYPE_COLORS[type] || "#94a3b8";
      return {
        id: n.id,
        position: { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) },
        data: { label: n.label || n.id, type, raw: n },
        style: {
          background: "rgba(15, 22, 38, 0.9)",
          border: `1.5px solid ${color}`,
          color: "#e2e8f0",
          padding: "8px 12px",
          borderRadius: 12,
          fontSize: 12,
          fontWeight: 600,
          minWidth: 110,
          textAlign: "center" as const,
          boxShadow: `0 0 18px ${color}33`,
        },
      };
    });
  }, [nodes, height]);

  const rfEdges: Edge[] = useMemo(() => {
    return (edges || []).map((e, i) => ({
      id: `${e.source}-${e.target}-${e.relation || ""}-${i}`,
      source: e.source,
      target: e.target,
      label: e.relation,
      animated: true,
      style: { stroke: "#22d3ee66", strokeWidth: 1.2 },
      labelStyle: { fill: "#94a3b8", fontSize: 10, fontWeight: 600 },
      labelBgStyle: { fill: "#0a0f1c", fillOpacity: 0.7 },
    }));
  }, [edges]);

  return (
    <div className="rounded-2xl overflow-hidden border border-white/5" style={{ height }}>
      <ReactFlow
        nodes={rfNodes}
        edges={rfEdges}
        fitView
        onNodeClick={(_, node) => onNodeClick?.(node.id)}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={24} color="#1a2238" />
        <MiniMap pannable maskColor="rgba(5,7,13,0.7)" nodeColor={(n) => TYPE_COLORS[(n.data as any)?.type] || "#94a3b8"} />
        <Controls />
      </ReactFlow>
    </div>
  );
}
