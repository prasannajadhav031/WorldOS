"use client";

import { useQuery } from "@tanstack/react-query";

import { listDataSources } from "@/lib/api";

/**
 * Data Sources screen surface (WORLDOS.md §3.4 Screen 14) over the Phase 2
 * registry: provider, dataset, licence, format, coverage, last ingestion.
 * Dataset catalogue content itself (real ingested datasets) is Phase 4.
 */
export function DataSourcesPanel() {
  const sourcesQuery = useQuery({
    queryKey: ["data-sources"],
    queryFn: ({ signal }) => listDataSources(signal),
    retry: false,
  });

  return (
    <div className="overflow-y-auto">
      <h1 className="text-xl font-semibold">Data Sources</h1>
      <p className="mt-1 max-w-prose text-sm text-text-secondary">
        Registered dataset sources with licence terms and ingestion freshness.
        No dataset is ingested yet — selection and licensing are Phase 4 work
        (§1.8); this registry is what they will be recorded in.
      </p>

      {sourcesQuery.isPending && <p className="mt-4 text-sm text-warning">Loading data sources…</p>}
      {sourcesQuery.isError && (
        <p className="mt-4 text-sm text-critical">
          Could not load data sources: {sourcesQuery.error.message}
        </p>
      )}
      {sourcesQuery.isSuccess && sourcesQuery.data.length === 0 && (
        <p className="mt-4 rounded-md border border-border bg-panel p-4 text-sm text-text-secondary">
          No data sources registered yet. Sources are added through the API
          with provider, dataset, and licence metadata (§5.8) before any
          ingestion is configured.
        </p>
      )}
      {sourcesQuery.isSuccess && sourcesQuery.data.length > 0 && (
        <ul className="mt-4 space-y-3">
          {sourcesQuery.data.map((source) => (
            <li key={source.id} className="rounded-md border border-border bg-panel p-4">
              <p className="text-sm font-semibold text-text-primary">{source.dataset_name}</p>
              <p className="font-mono text-xs text-text-secondary">{source.provider_name}</p>
              <dl className="mt-2 grid gap-1 font-mono text-xs text-text-secondary sm:grid-cols-2">
                <div>Licence: <span className="text-text-primary">{source.licence ?? "not specified"}</span></div>
                <div>Format: <span className="text-text-primary">{source.format ?? "—"}</span></div>
                <div>Coverage: <span className="text-text-primary">{source.geographic_coverage ?? "—"}</span></div>
                <div>
                  Last ingested:{" "}
                  <span className="text-text-primary">{source.last_ingested_at ?? "never"}</span>
                </div>
              </dl>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
