"use client";

import { useQuery } from "@tanstack/react-query";

import { getLayers, getOverview, listEntities } from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

/**
 * World Overview dashboard (WORLDOS.md §3.4 Screen 04).
 * All numbers are live registry counts from the backend — they describe the
 * state of the registry itself, not world statistics. World indicators with
 * units/sources/status arrive with datasets in Phase 4 (§4.7), and nothing
 * here is presented as one.
 */
export function Dashboard() {
  const setSelectedLayerId = useShellStore((state) => state.setSelectedLayerId);
  const setActiveSection = useShellStore((state) => state.setActiveSection);
  const inspectEntity = useShellStore((state) => state.inspectEntity);

  const overviewQuery = useQuery({
    queryKey: ["overview"],
    queryFn: ({ signal }) => getOverview(signal),
    retry: false,
  });
  const layersQuery = useQuery({
    queryKey: ["layers"],
    queryFn: ({ signal }) => getLayers(signal),
    retry: false,
  });
  const recentQuery = useQuery({
    queryKey: ["entities", 5],
    queryFn: ({ signal }) => listEntities({ limit: 5 }, signal),
    retry: false,
  });

  const openLayer = (layerId: string) => {
    setSelectedLayerId(layerId);
    setActiveSection("Explore Earth");
  };

  return (
    <div className="space-y-6 overflow-y-auto">
      <div>
        <h1 className="text-xl font-semibold">World Home</h1>
        <p className="mt-1 max-w-prose text-sm text-text-secondary">
          Earth at a glance: how many systems, places, and measures WORLDOS
          tracks so far. These counts describe the registry itself — for the
          world&apos;s actual numbers (GDP, population, energy…), open
          Understand the World.
        </p>
      </div>

      {overviewQuery.isError && (
        <p className="rounded-md border border-border bg-panel p-4 text-sm text-critical">
          Overview unavailable: {overviewQuery.error.message}. Start the backend
          and this dashboard reconnects on refresh.
        </p>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard label="Systems of the world" value={overviewQuery.data?.layers} pending={overviewQuery.isPending} />
        <StatCard label="Kinds of objects" value={overviewQuery.data?.entity_types} pending={overviewQuery.isPending} />
        <StatCard label="Measures tracked" value={overviewQuery.data?.variables} pending={overviewQuery.isPending} />
        <StatCard label="Places" value={overviewQuery.data?.geographic_regions} pending={overviewQuery.isPending} />
        <StatCard label="Registered objects" value={overviewQuery.data?.world_entities} pending={overviewQuery.isPending} />
      </div>

      <section>
        <h2 className="text-sm font-semibold tracking-wide text-text-secondary">
          Twelve world layers — open in Explorer
        </h2>
        {layersQuery.isPending && <p className="mt-2 text-sm text-warning">Loading layers…</p>}
        {layersQuery.isSuccess && (
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {layersQuery.data.map((layer) => (
              <button
                key={layer.id}
                type="button"
                onClick={() => openLayer(layer.id)}
                className="rounded-md border border-border bg-panel px-3 py-2 text-left hover:bg-elevated"
              >
                <span className="block font-mono text-xs text-text-secondary">
                  {layer.layer_code}
                </span>
                <span className="block text-sm text-text-primary">{layer.layer_name}</span>
              </button>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-md border border-border bg-panel p-4">
        <h2 className="text-sm font-semibold">Recently registered entities</h2>
        {recentQuery.isPending && <p className="mt-2 text-sm text-warning">Loading…</p>}
        {recentQuery.isError && (
          <p className="mt-2 text-sm text-critical">{recentQuery.error.message}</p>
        )}
        {recentQuery.isSuccess && recentQuery.data.length === 0 && (
          <p className="mt-2 text-sm text-text-secondary">
            No entities registered yet. The registry starts empty by design;
            entities are added via the API with provenance (§5.16).
          </p>
        )}
        {recentQuery.isSuccess && recentQuery.data.length > 0 && (
          <ul className="mt-2 space-y-1">
            {recentQuery.data.map((entity) => (
              <li key={entity.id}>
                <button
                  type="button"
                  onClick={() => inspectEntity(entity.id)}
                  className="w-full rounded px-2 py-1.5 text-left hover:bg-elevated"
                >
                  <span className="text-sm text-text-primary">{entity.entity_name}</span>{" "}
                  <span className="font-mono text-xs text-text-secondary">
                    {entity.entity_type_code} · {entity.data_status}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function StatCard({
  label,
  value,
  pending,
}: {
  label: string;
  value: number | undefined;
  pending: boolean;
}) {
  return (
    <div className="rounded-md border border-border bg-panel p-4">
      <p className="text-xs tracking-wide text-text-secondary">{label}</p>
      <p className="mt-1 font-mono text-2xl text-text-primary">
        {pending ? "…" : value ?? "—"}
      </p>
    </div>
  );
}
