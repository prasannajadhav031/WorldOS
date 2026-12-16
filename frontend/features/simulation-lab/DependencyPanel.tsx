"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { formatValue } from "@/components/line-chart";
import {
  estimateDependencyImpact,
  getDependencyGraph,
  listRegions,
  type DependencyGraph,
} from "@/lib/api";

/**
 * Dependency visualization + impact estimator (WORLDOS.md §6.2 Phase 6).
 * Nodes are laid out in columns by longest-path depth (feedback back-edges
 * are cut for layout only; the engine still traverses them with damping).
 * Clicking a node selects it as the impact start variable.
 */
export function DependencyPanel() {
  const [startCode, setStartCode] = useState<string | null>(null);
  const [changePercent, setChangePercent] = useState<string>("10");
  const [regionCode, setRegionCode] = useState<string>("IN");

  const graphQuery = useQuery({
    queryKey: ["dependency-graph"],
    queryFn: ({ signal }) => getDependencyGraph(signal),
    retry: false,
  });

  const regionsQuery = useQuery({
    queryKey: ["regions"],
    queryFn: ({ signal }) => listRegions(signal),
    retry: false,
  });

  const impactMutation = useMutation({
    mutationFn: () =>
      estimateDependencyImpact(
        startCode as string,
        Number(changePercent),
        regionCode,
      ),
  });

  const layout = useMemo(
    () => (graphQuery.data ? computeLayout(graphQuery.data) : null),
    [graphQuery.data],
  );

  const effectiveStart =
    startCode ??
    graphQuery.data?.nodes.find((n) => n.variable_code === "gdp_billion_usd")
      ?.variable_code ??
    graphQuery.data?.nodes[0]?.variable_code ??
    null;

  return (
    <section className="rounded-md border border-border bg-panel p-4">
      <h2 className="text-base font-semibold">Dependency graph</h2>
      <p className="mt-1 max-w-prose text-sm text-text-secondary">
        Registered cross-system dependencies (elasticities are v1 assumptions
        from the model registry — see each edge&apos;s validation status).
        Cyan solid = positive influence, amber dashed = negative. Labels show
        elasticity × delay in years. Click a node to use it as the impact
        start variable.
      </p>

      {graphQuery.isPending && <p className="mt-3 text-sm text-warning">Loading graph…</p>}
      {graphQuery.isError && (
        <p className="mt-3 text-sm text-critical">
          Could not load dependency graph: {graphQuery.error.message}
        </p>
      )}
      {layout && graphQuery.data && (
        <div className="mt-3 overflow-x-auto">
          <svg
            viewBox={`0 0 ${layout.width} ${layout.height}`}
            role="img"
            aria-label="Dependency graph visualization"
            className="min-w-[720px] w-full"
          >
            <defs>
              <marker id="arrow-positive" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
                <path d="M0,0 L7,3 L0,6 Z" fill="#38D9E6" />
              </marker>
              <marker id="arrow-negative" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
                <path d="M0,0 L7,3 L0,6 Z" fill="#E9B44C" />
              </marker>
            </defs>
            {graphQuery.data.edges.map((edge) => {
              if (!edge.source_code || !edge.target_code) return null;
              const from = layout.positions.get(edge.source_code);
              const to = layout.positions.get(edge.target_code);
              if (!from || !to) return null;
              const negative = edge.influence_direction === "negative";
              const midX = (from.x + to.x) / 2;
              const midY = (from.y + to.y) / 2;
              return (
                <g key={edge.id}>
                  <line
                    x1={from.x}
                    y1={from.y}
                    x2={to.x}
                    y2={to.y}
                    stroke={negative ? "#E9B44C" : "#38D9E6"}
                    strokeWidth="1.5"
                    strokeDasharray={negative ? "5 4" : undefined}
                    markerEnd={`url(#arrow-${negative ? "negative" : "positive"})`}
                    opacity="0.85"
                  />
                  <text
                    x={midX}
                    y={midY - 4}
                    textAnchor="middle"
                    fontSize="10"
                    fill="#98A9BC"
                    fontFamily="monospace"
                  >
                    ×{edge.elasticity}
                    {edge.time_delay_years > 0 ? ` · ${edge.time_delay_years}y` : ""}
                  </text>
                </g>
              );
            })}
            {graphQuery.data.nodes.map((node) => {
              const pos = layout.positions.get(node.variable_code);
              if (!pos) return null;
              const selected = node.variable_code === effectiveStart;
              return (
                <g
                  key={node.id}
                  onClick={() => {
                    setStartCode(node.variable_code);
                    impactMutation.reset();
                  }}
                  className="cursor-pointer"
                >
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r="26"
                    fill={selected ? "#1D2C40" : "#101A2B"}
                    stroke={selected ? "#4C9AFF" : "#29394D"}
                    strokeWidth={selected ? 2.5 : 1.5}
                  >
                    <title>{`${node.name} (${node.variable_code})`}</title>
                  </circle>
                  <text
                    x={pos.x}
                    y={pos.y + 42}
                    textAnchor="middle"
                    fontSize="10"
                    fill={selected ? "#F1F5F9" : "#98A9BC"}
                    fontFamily="monospace"
                  >
                    {shortLabel(node.variable_code)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-end gap-3 border-t border-border pt-4">
        <div>
          <label htmlFor="impact-variable" className="block text-xs text-text-secondary">
            Start variable
          </label>
          <select
            id="impact-variable"
            value={effectiveStart ?? ""}
            onChange={(event) => {
              setStartCode(event.target.value);
              impactMutation.reset();
            }}
            className="mt-1 rounded border border-border bg-elevated px-2 py-1.5 font-mono text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          >
            {graphQuery.data?.nodes.map((node) => (
              <option key={node.id} value={node.variable_code}>
                {node.variable_code}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="impact-change" className="block text-xs text-text-secondary">
            Change (%)
          </label>
          <input
            id="impact-change"
            type="number"
            value={changePercent}
            onChange={(event) => setChangePercent(event.target.value)}
            className="mt-1 w-24 rounded border border-border bg-elevated px-2 py-1.5 font-mono text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="impact-region" className="block text-xs text-text-secondary">
            Region
          </label>
          <select
            id="impact-region"
            value={regionCode}
            onChange={(event) => setRegionCode(event.target.value)}
            className="mt-1 rounded border border-border bg-elevated px-2 py-1.5 text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          >
            {regionsQuery.data?.map((region) => (
              <option key={region.id} value={region.region_code}>
                {region.region_name} ({region.region_code})
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          disabled={!effectiveStart || impactMutation.isPending || changePercent === ""}
          onClick={() => impactMutation.mutate()}
          className="rounded bg-scientific-blue px-3 py-1.5 text-sm font-medium text-deep-space disabled:opacity-60"
        >
          {impactMutation.isPending ? "Estimating…" : "Estimate downstream impact"}
        </button>
      </div>

      {impactMutation.isError && (
        <p className="mt-3 text-sm text-critical">
          Impact estimate failed: {impactMutation.error.message}
        </p>
      )}

      {impactMutation.data && (
        <div className="mt-4 space-y-3">
          {impactMutation.data.impacts.length === 0 ? (
            <p className="text-sm text-text-secondary">
              No downstream variables are reachable from {impactMutation.data.variable_code}{" "}
              in the registered graph.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full font-mono text-xs text-text-secondary">
                <thead>
                  <tr className="text-left">
                    <th className="py-1 pr-4">Variable</th>
                    <th className="py-1 pr-4">Effect %</th>
                    <th className="py-1 pr-4">Arrival</th>
                    <th className="py-1">Path</th>
                  </tr>
                </thead>
                <tbody>
                  {impactMutation.data.impacts.map((impact, index) => (
                    <tr key={`${impact.variable_code}-${impact.arrival_offset_years}-${index}`} className="border-t border-border">
                      <td className="py-1 pr-4 text-text-primary">{impact.variable_code}</td>
                      <td className={`py-1 pr-4 ${impact.effect_percent < 0 ? "text-warning" : "text-world-green"}`}>
                        {formatValue(impact.effect_percent)}%
                      </td>
                      <td className="py-1 pr-4">+{impact.arrival_offset_years}y</td>
                      <td className="py-1">{impact.path.join(" → ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {impactMutation.data.cycles_detected.length > 0 && (
            <p className="font-mono text-xs text-warning">
              Feedback cycles encountered (damped):{" "}
              {impactMutation.data.cycles_detected.map((cycle) => cycle.join(" → ")).join(" | ")}
            </p>
          )}
          <ul className="list-disc space-y-1 pl-5 text-xs text-text-secondary">
            {impactMutation.data.assumptions.map((assumption) => (
              <li key={assumption}>{assumption}</li>
            ))}
          </ul>
          {impactMutation.data.warnings.map((warning) => (
            <p key={warning} className="text-xs text-warning">{warning}</p>
          ))}
        </div>
      )}
    </section>
  );
}

function shortLabel(code: string): string {
  const trimmed = code.replace(/_percent$/, "").replace(/_gwh$/, "").replace(/_billion_usd$/, "");
  return trimmed.length > 22 ? `${trimmed.slice(0, 21)}…` : trimmed;
}

function computeLayout(graph: DependencyGraph): {
  positions: Map<string, { x: number; y: number }>;
  width: number;
  height: number;
} {
  const adjacency = new Map<string, string[]>();
  for (const node of graph.nodes) adjacency.set(node.variable_code, []);
  for (const edge of graph.edges) {
    if (edge.source_code && edge.target_code) {
      adjacency.get(edge.source_code)?.push(edge.target_code);
    }
  }

  const memo = new Map<string, number>();
  const depthOf = (code: string, stack = new Set<string>()): number => {
    if (memo.has(code)) return memo.get(code) as number;
    if (stack.has(code)) return 0; // feedback back-edge cut for layout only
    stack.add(code);
    let depth = 0;
    for (const next of adjacency.get(code) ?? []) {
      depth = Math.max(depth, depthOf(next, stack) + 1);
    }
    stack.delete(code);
    memo.set(code, depth);
    return depth;
  };

  // Longest-path-from-source layering: invert via depth-to-sink.
  const maxSinkDepth = Math.max(0, ...graph.nodes.map((n) => depthOf(n.variable_code)));
  const layerOf = new Map<string, number>();
  for (const node of graph.nodes) {
    layerOf.set(node.variable_code, maxSinkDepth - depthOf(node.variable_code));
  }
  const maxLayer = Math.max(0, ...layerOf.values());

  const byLayer = new Map<number, string[]>();
  for (const [code, layer] of layerOf) {
    byLayer.set(layer, [...(byLayer.get(layer) ?? []), code].sort());
  }

  const columnWidth = 176;
  const rowHeight = 96;
  const width = Math.max(720, (maxLayer + 1) * columnWidth + 80);
  const maxRows = Math.max(1, ...[...byLayer.values()].map((codes) => codes.length));
  const height = Math.max(280, maxRows * rowHeight + 80);

  const positions = new Map<string, { x: number; y: number }>();
  for (const [layer, codes] of byLayer) {
    codes.forEach((code, index) => {
      positions.set(code, {
        x: 70 + layer * columnWidth,
        y: 56 + index * rowHeight,
      });
    });
  }
  return { positions, width, height };
}
