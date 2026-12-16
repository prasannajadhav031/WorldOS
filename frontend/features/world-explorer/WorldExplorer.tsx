"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";

import { WorldMap } from "@/components/world-map";
import { entityCoordinates, getLayers, listEntities } from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

/**
 * World Explorer (WORLDOS.md §3.4 Screen 05): interactive Earth with layer
 * selection and an entity list feeding the inspector. Entities are fetched
 * once (capped, with an explicit truncation note) and filtered client-side
 * by the selected layer; only entities with coordinates are plotted, and
 * the map clusters them (§4.6 LOD) instead of drawing every point.
 */
const ENTITY_LIMIT = 1000;

export function WorldExplorer() {
  const selectedLayerId = useShellStore((state) => state.selectedLayerId);
  const setSelectedLayerId = useShellStore((state) => state.setSelectedLayerId);
  const selectedEntityId = useShellStore((state) => state.selectedEntityId);
  const setSelectedEntityId = useShellStore((state) => state.setSelectedEntityId);

  const layersQuery = useQuery({
    queryKey: ["layers"],
    queryFn: ({ signal }) => getLayers(signal),
    retry: false,
  });

  const entitiesQuery = useQuery({
    queryKey: ["entities", ENTITY_LIMIT],
    queryFn: ({ signal }) => listEntities({ limit: ENTITY_LIMIT }, signal),
    retry: false,
  });

  const allEntities = useMemo(() => entitiesQuery.data ?? [], [entitiesQuery.data]);

  const visibleEntities = useMemo(
    () =>
      selectedLayerId === null
        ? allEntities
        : allEntities.filter((entity) => entity.layer_id === selectedLayerId),
    [allEntities, selectedLayerId],
  );

  const plottedCount = useMemo(
    () => visibleEntities.filter((entity) => entityCoordinates(entity) !== null).length,
    [visibleEntities],
  );

  return (
    <div className="flex min-h-0 flex-1 gap-4">
      <div className="flex w-72 shrink-0 flex-col gap-4 overflow-y-auto">
        <section className="rounded-md border border-border bg-panel p-3">
          <h2 className="text-xs font-semibold tracking-wide text-text-secondary">
            World layer
          </h2>
          {layersQuery.isPending && <p className="mt-2 text-xs text-warning">Loading layers…</p>}
          {layersQuery.isError && (
            <p className="mt-2 text-xs text-critical">
              Could not load layers: {layersQuery.error.message}
            </p>
          )}
          {layersQuery.isSuccess && (
            <ul className="mt-2 space-y-1">
              <li>
                <button
                  type="button"
                  onClick={() => setSelectedLayerId(null)}
                  className={`w-full rounded px-2 py-1.5 text-left text-sm ${
                    selectedLayerId === null
                      ? "bg-elevated text-text-primary"
                      : "text-text-secondary hover:bg-elevated/60 hover:text-text-primary"
                  }`}
                >
                  All layers
                  <span className="float-right font-mono text-xs">{allEntities.length}</span>
                </button>
              </li>
              {layersQuery.data.map((layer) => {
                const count = allEntities.filter((e) => e.layer_id === layer.id).length;
                return (
                  <li key={layer.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedLayerId(layer.id)}
                      className={`w-full rounded px-2 py-1.5 text-left text-sm ${
                        selectedLayerId === layer.id
                          ? "bg-elevated text-text-primary"
                          : "text-text-secondary hover:bg-elevated/60 hover:text-text-primary"
                      }`}
                    >
                      <span className="font-mono text-xs text-text-secondary">
                        {layer.layer_code.slice(0, 2)} ·
                      </span>{" "}
                      {layer.layer_name}
                      <span className="float-right font-mono text-xs">{count}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="min-h-0 flex-1 rounded-md border border-border bg-panel p-3">
          <h2 className="text-xs font-semibold tracking-wide text-text-secondary">
            Entities{" "}
            <span className="font-mono normal-case">
              ({visibleEntities.length} shown · {plottedCount} plotted)
            </span>
          </h2>
          {entitiesQuery.isPending && <p className="mt-2 text-xs text-warning">Loading entities…</p>}
          {entitiesQuery.isError && (
            <p className="mt-2 text-xs text-critical">
              Could not load entities: {entitiesQuery.error.message}
            </p>
          )}
          {entitiesQuery.isSuccess && visibleEntities.length === 0 && (
            <p className="mt-2 text-xs text-text-secondary">
              No entities registered for this layer yet. Entities appear here
              once they are added to the registry — nothing is simulated.
            </p>
          )}
          {entitiesQuery.isSuccess && (
            <>
              <ul className="mt-2 space-y-1 overflow-y-auto pr-1" style={{ maxHeight: "320px" }}>
                {visibleEntities.map((entity) => (
                  <li key={entity.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedEntityId(entity.id)}
                      className={`w-full rounded px-2 py-1.5 text-left ${
                        selectedEntityId === entity.id
                          ? "bg-elevated"
                          : "hover:bg-elevated/60"
                      }`}
                    >
                      <span className="block truncate text-sm text-text-primary">
                        {entity.entity_name}
                      </span>
                      <span className="block font-mono text-xs text-text-secondary">
                        {entity.entity_type_name ?? entity.entity_type_code ?? "unknown type"} ·{" "}
                        {entity.data_status}
                        {entityCoordinates(entity) === null ? " · no coordinates" : ""}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              {allEntities.length >= ENTITY_LIMIT && (
                <p className="mt-2 font-mono text-xs text-warning">
                  Registry capped at {ENTITY_LIMIT} loaded entities — refine with search/layer.
                </p>
              )}
            </>
          )}
        </section>
      </div>

      <div className="flex min-w-0 flex-1 flex-col rounded-md border border-border bg-panel p-2">
        <WorldMap
          entities={visibleEntities}
          selectedEntityId={selectedEntityId}
          onSelectEntity={setSelectedEntityId}
        />
        <p className="px-1 pt-2 font-mono text-xs text-text-secondary">
          © OpenStreetMap contributors · clusters expand on zoom (LOD) · click a point to inspect
        </p>
      </div>
    </div>
  );
}
