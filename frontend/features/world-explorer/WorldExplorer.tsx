"use client";

import { useQuery } from "@tanstack/react-query";
import type { Map as MapLibreMap } from "maplibre-gl";
import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { entityCoordinates, getLayers, listEntities, listRegions } from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

// Lazy-load the globe so it never blocks the rest of the interface (§13).
const WorldMap = dynamic(
  () => import("@/components/world-map").then((module) => module.WorldMap),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-full min-h-[420px] w-full flex-1 items-center justify-center rounded-xl bg-midnight">
        <p className="text-sm text-text-secondary">Preparing Earth…</p>
      </div>
    ),
  },
);

/** Approximate viewpoints for seeded regions (navigation only, not data). */
const REGION_VIEWPOINTS: Record<string, [number, number]> = {
  global: [20, 20],
  IN: [78.5, 21.5],
  US: [-98, 39],
  CN: [104, 35],
  BR: [-52, -10],
  DE: [10.4, 51.1],
  JP: [138.8, 36.8],
};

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
  const selectedRegionCode = useShellStore((state) => state.selectedRegionCode);
  const setSelectedRegionCode = useShellStore((state) => state.setSelectedRegionCode);
  const [mapInstance, setMapInstance] = useState<MapLibreMap | null>(null);
  const [markersVisible, setMarkersVisible] = useState(true);
  const previousRegionCode = useRef(selectedRegionCode);

  const handleMapReady = useCallback((map: MapLibreMap | null) => {
    setMapInstance(map);
  }, []);

  const regionsQuery = useQuery({
    queryKey: ["regions"],
    queryFn: ({ signal }) => listRegions(signal),
    retry: false,
  });

  // Fly to the newly selected region (skip the initial mount).
  useEffect(() => {
    if (previousRegionCode.current === selectedRegionCode) return;
    previousRegionCode.current = selectedRegionCode;
    if (!mapInstance) return;
    const region = regionsQuery.data?.find((r) => r.region_code === selectedRegionCode);
    const geometry = region?.geometry;
    let center: [number, number] | undefined;
    if (
      geometry?.type === "Point" &&
      Array.isArray(geometry.coordinates) &&
      typeof geometry.coordinates[0] === "number" &&
      typeof geometry.coordinates[1] === "number"
    ) {
      center = [geometry.coordinates[0], geometry.coordinates[1]];
    } else {
      center = REGION_VIEWPOINTS[selectedRegionCode];
    }
    if (center) {
      mapInstance.flyTo({ center, zoom: 3.2, duration: 1800 });
    }
  }, [selectedRegionCode, mapInstance, regionsQuery.data]);

  const toggleMarkers = () => {
    const next = !markersVisible;
    setMarkersVisible(next);
    if (mapInstance) {
      for (const layer of ["entity-clusters", "entity-cluster-count", "entity-points", "entity-selected"] as const) {
        if (mapInstance.getLayer(layer)) {
          mapInstance.setLayoutProperty(layer, "visibility", next ? "visible" : "none");
        }
      }
    }
  };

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
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Explore Earth</h1>
          <p className="mt-0.5 max-w-prose text-sm text-text-secondary">
            Spin the globe, pick a system of the world, and click a marker to
            inspect a real registered place or object.
          </p>
        </div>
        <div>
          <label htmlFor="explorer-region" className="block text-xs text-text-secondary">
            Region
          </label>
          <select
            id="explorer-region"
            value={selectedRegionCode}
            onChange={(event) => setSelectedRegionCode(event.target.value)}
            className="mt-1 rounded-full border border-border bg-panel px-3 py-1.5 text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          >
            {regionsQuery.data?.map((region) => (
              <option key={region.id} value={region.region_code}>
                {region.region_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-4 lg:flex-row">
      <div className="flex w-full shrink-0 flex-col gap-4 overflow-y-auto lg:w-72">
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

      <div className="flex min-w-0 flex-1 flex-col rounded-xl border border-border bg-panel p-2">
        <div className="relative min-h-0 flex-1 overflow-hidden rounded-lg">
          <WorldMap
            entities={visibleEntities}
            selectedEntityId={selectedEntityId}
            onSelectEntity={setSelectedEntityId}
            onMapReady={handleMapReady}
          />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 shadow-[inset_0_0_120px_rgba(5,10,18,0.55)]"
          />
          <div className="glass absolute bottom-3 left-1/2 z-10 flex -translate-x-1/2 items-center gap-1 rounded-full px-2 py-1.5">
            <button
              type="button"
              aria-label="Zoom out"
              onClick={() => mapInstance?.zoomOut()}
              className="rounded-full px-2.5 py-1 text-sm text-text-primary hover:bg-elevated"
            >
              −
            </button>
            <button
              type="button"
              aria-label="Zoom in"
              onClick={() => mapInstance?.zoomIn()}
              className="rounded-full px-2.5 py-1 text-sm text-text-primary hover:bg-elevated"
            >
              +
            </button>
            <button
              type="button"
              onClick={() =>
                mapInstance?.flyTo({ center: [20, 20], zoom: 1.2, duration: 1500 })
              }
              className="rounded-full px-2.5 py-1 text-xs text-text-primary hover:bg-elevated"
            >
              Global view
            </button>
            <span aria-hidden className="mx-1 h-4 w-px bg-border" />
            <label htmlFor="toolbar-layer" className="sr-only">
              Layer
            </label>
            <select
              id="toolbar-layer"
              value={selectedLayerId ?? "all"}
              onChange={(event) =>
                setSelectedLayerId(event.target.value === "all" ? null : event.target.value)
              }
              className="max-w-36 rounded-full bg-transparent px-1 py-1 text-xs text-text-primary focus:outline-none"
            >
              <option value="all">All layers</option>
              {layersQuery.data?.map((layer) => (
                <option key={layer.id} value={layer.id}>
                  {layer.layer_name}
                </option>
              ))}
            </select>
            <button
              type="button"
              aria-pressed={markersVisible}
              onClick={toggleMarkers}
              className={`rounded-full px-2.5 py-1 text-xs ${
                markersVisible
                  ? "bg-elevated text-text-primary"
                  : "text-text-secondary hover:bg-elevated"
              }`}
            >
              Markers {markersVisible ? "on" : "off"}
            </button>
          </div>
        </div>
        <p className="px-1 pt-2 font-mono text-xs text-text-secondary">
          © OpenStreetMap contributors · clusters expand on zoom · click a point to inspect it
        </p>
      </div>
      </div>
    </div>
  );
}
