"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";

import { getLayerDetail, getLayers, listEntities } from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

/**
 * World Systems (WORLDOS.md §3.4 Screen 07): the twelve layers with their
 * registered entity types and core variables, all live from the backend
 * ontology (Phase 1/TASK 02). Counts are computed from registry responses.
 */
/** Plain-language layer descriptions + simple glyphs (by layer number). */
const LAYER_META: Record<string, { description: string; glyph: string }> = {
  "01": { description: "Satellites and everything in orbit above Earth.", glyph: "◉" },
  "02": { description: "The air around us — temperature, pressure, and pollution.", glyph: "◎" },
  "03": { description: "Oceans, rivers, lakes, and groundwater.", glyph: "≈" },
  "04": { description: "Land, rocks, minerals, and natural resources.", glyph: "▲" },
  "05": { description: "Forests, wildlife, and living ecosystems.", glyph: "❧" },
  "06": { description: "People: population, cities, and society.", glyph: "●" },
  "07": { description: "Buildings, roads, bridges, and city infrastructure.", glyph: "▦" },
  "08": { description: "Devices, networks, and the digital layer.", glyph: "▤" },
  "09": { description: "How electricity is made, moved, and priced.", glyph: "ϟ" },
  "10": { description: "Factories, ports, and supply chains.", glyph: "⚙" },
  "11": { description: "Money, markets, jobs, and prices.", glyph: "$" },
  "12": { description: "Governments, laws, and global politics.", glyph: "⚖" },
};

export function SystemsBrowser() {
  const selectedLayerId = useShellStore((state) => state.selectedLayerId);
  const setSelectedLayerId = useShellStore((state) => state.setSelectedLayerId);
  const inspectEntity = useShellStore((state) => state.inspectEntity);

  const layersQuery = useQuery({
    queryKey: ["layers"],
    queryFn: ({ signal }) => getLayers(signal),
    retry: false,
  });

  const entitiesQuery = useQuery({
    queryKey: ["entities", 1000],
    queryFn: ({ signal }) => listEntities({ limit: 1000 }, signal),
    retry: false,
  });

  const effectiveLayerId =
    selectedLayerId ?? layersQuery.data?.[0]?.id ?? null;

  const detailQuery = useQuery({
    queryKey: ["layer-detail", effectiveLayerId],
    queryFn: ({ signal }) => getLayerDetail(effectiveLayerId as string, signal),
    enabled: effectiveLayerId !== null,
    retry: false,
  });

  useEffect(() => {
    if (selectedLayerId === null && layersQuery.data?.[0]) {
      setSelectedLayerId(layersQuery.data[0].id);
    }
  }, [layersQuery.data, selectedLayerId, setSelectedLayerId]);

  const layerEntities = (entitiesQuery.data ?? []).filter(
    (entity) => entity.layer_id === effectiveLayerId,
  );

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      <div>
        <h1 className="text-xl font-semibold">World Systems</h1>
        <p className="mt-0.5 max-w-prose text-sm text-text-secondary">
          Twelve interconnected systems make up the planet. Open one to see
          what it contains, what we measure, and how it connects to the rest.
        </p>
      </div>
      <div className="flex min-h-0 flex-1 flex-col gap-4 lg:flex-row">
      <nav aria-label="World layers" className="w-full shrink-0 overflow-y-auto lg:w-72">
        {layersQuery.isPending && <p className="text-sm text-warning">Loading layers…</p>}
        {layersQuery.isError && (
          <p className="text-sm text-critical">Could not load layers: {layersQuery.error.message}</p>
        )}
        {layersQuery.isSuccess && (
          <ul className="space-y-1">
            {layersQuery.data.map((layer) => (
              <li key={layer.id}>
                <button
                  type="button"
                  onClick={() => setSelectedLayerId(layer.id)}
                  className={`w-full rounded-md border px-3 py-2 text-left ${
                    layer.id === effectiveLayerId
                      ? "border-scientific-blue bg-elevated"
                      : "border-border bg-panel hover:bg-elevated/60"
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <span
                      aria-hidden
                      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-elevated text-base text-cyan-accent"
                    >
                      {LAYER_META[layer.layer_code.slice(0, 2)]?.glyph ?? "•"}
                    </span>
                    <span>
                      <span className="block text-sm text-text-primary">{layer.layer_name}</span>
                      <span className="block text-[11px] leading-snug text-text-secondary">
                        {LAYER_META[layer.layer_code.slice(0, 2)]?.description}
                      </span>
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </nav>

      <div className="min-w-0 flex-1 overflow-y-auto">
        {detailQuery.isPending && <p className="text-sm text-warning">Loading layer…</p>}
        {detailQuery.isError && (
          <p className="text-sm text-critical">Could not load layer: {detailQuery.error.message}</p>
        )}
        {detailQuery.isSuccess && (
          <div className="space-y-4">
            <div>
              <h2 className="text-lg font-semibold">{detailQuery.data.layer_name}</h2>
              <p className="mt-1 text-sm text-text-secondary">
                {detailQuery.data.description ??
                  LAYER_META[detailQuery.data.layer_code.slice(0, 2)]?.description}
              </p>
              <p className="mt-1 font-mono text-xs text-text-secondary">
                {detailQuery.data.entity_types.length} entity types ·{" "}
                {detailQuery.data.variables.length} core variables ·{" "}
                {layerEntities.length} registered entities
              </p>
            </div>

            <section className="rounded-md border border-border bg-panel p-4">
              <h3 className="text-sm font-semibold">Entity types</h3>
              <ul className="mt-2 flex flex-wrap gap-2">
                {detailQuery.data.entity_types.map((type) => (
                  <li
                    key={type.id}
                    className="rounded border border-border bg-elevated px-2 py-1 font-mono text-xs text-text-primary"
                  >
                    {type.type_code} · {type.type_name}
                  </li>
                ))}
              </ul>
            </section>

            <section className="rounded-md border border-border bg-panel p-4">
              <h3 className="text-sm font-semibold">Core variables</h3>
              <ul className="mt-2 divide-y divide-border">
                {detailQuery.data.variables.map((variable) => (
                  <li key={variable.id} className="flex items-baseline justify-between py-1.5">
                    <span className="text-sm text-text-primary">
                      {variable.name}{" "}
                      <span className="font-mono text-xs text-text-secondary">
                        {variable.variable_code}
                      </span>
                    </span>
                    <span className="font-mono text-xs text-text-secondary">
                      {variable.unit ?? "unitless"} · {variable.data_type}
                    </span>
                  </li>
                ))}
              </ul>
              {detailQuery.data.variables.length === 0 && (
                <p className="mt-1 text-xs text-text-secondary">
                  No variables defined for this layer yet.
                </p>
              )}
            </section>

            <section className="rounded-md border border-border bg-panel p-4">
              <h3 className="text-sm font-semibold">Registered entities</h3>
              {layerEntities.length === 0 ? (
                <p className="mt-1 text-xs text-text-secondary">
                  None registered yet — the registry starts empty by design
                  and fills via the API with provenance.
                </p>
              ) : (
                <ul className="mt-2 space-y-1">
                  {layerEntities.map((entity) => (
                    <li key={entity.id}>
                      <button
                        type="button"
                        onClick={() => inspectEntity(entity.id)}
                        className="w-full rounded px-2 py-1.5 text-left hover:bg-elevated"
                      >
                        <span className="block text-sm text-text-primary">{entity.entity_name}</span>
                        <span className="block font-mono text-xs text-text-secondary">
                          {entity.entity_type_code} · {entity.data_status}
                          {entity.country_code ? ` · ${entity.country_code}` : ""}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        )}
      </div>
      </div>
    </div>
  );
}
