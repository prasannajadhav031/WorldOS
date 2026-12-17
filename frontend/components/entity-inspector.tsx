"use client";

import { useQuery } from "@tanstack/react-query";

import {
  getEntity,
  getRegionalIndicators,
  listEntityObservations,
  listRegions,
} from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

const STATUS_CLASSES: Record<string, string> = {
  OBSERVED: "text-world-green",
  ESTIMATED: "text-warning",
  SIMULATED: "text-cyan-accent",
  UNKNOWN: "text-text-secondary",
};

/**
 * Entity inspector (WORLDOS.md §3.4 Screen 08, §4.5 right inspector).
 * Explicit loading/error/empty states (§3.6): an empty inspector explains
 * that nothing is selected, and missing observations say so — they are
 * never replaced with placeholder values.
 */
export function EntityInspector() {
  const entityId = useShellStore((state) => state.selectedEntityId);
  const setSelectedEntityId = useShellStore((state) => state.setSelectedEntityId);

  const entityQuery = useQuery({
    queryKey: ["entity", entityId],
    queryFn: ({ signal }) => getEntity(entityId as string, signal),
    enabled: entityId !== null,
    retry: false,
  });

  const observationsQuery = useQuery({
    queryKey: ["entity-observations", entityId],
    queryFn: ({ signal }) => listEntityObservations(entityId as string, signal),
    enabled: entityId !== null,
    retry: false,
  });

  const selectedRegionCode = useShellStore((state) => state.selectedRegionCode);
  const setActiveSection = useShellStore((state) => state.setActiveSection);

  const regionsQuery = useQuery({
    queryKey: ["regions"],
    queryFn: ({ signal }) => listRegions(signal),
    retry: false,
  });
  const selectedRegion =
    regionsQuery.data?.find((region) => region.region_code === selectedRegionCode) ?? null;

  const regionIndicatorsQuery = useQuery({
    queryKey: ["regional-indicators", selectedRegion?.id],
    queryFn: ({ signal }) => getRegionalIndicators(selectedRegion?.id as string, signal),
    enabled: entityId === null && selectedRegion !== null,
    retry: false,
  });

  return (
    <section aria-label="Entity inspector" className="rounded-md border border-border bg-panel p-4">
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-sm font-semibold tracking-wide">Entity inspector</h2>
        {entityId !== null && (
          <button
            type="button"
            onClick={() => setSelectedEntityId(null)}
            className="text-xs text-text-secondary hover:text-text-primary"
          >
            Clear
          </button>
        )}
      </div>

      {entityId === null && selectedRegion && (
        <div className="mt-3 space-y-3">
          <div>
            <p className="text-base font-semibold">{selectedRegion.region_name}</p>
            <p className="capitalize text-xs text-text-secondary">
              {selectedRegion.region_type} · {selectedRegion.region_code}
              {selectedRegion.country_code ? ` · ${selectedRegion.country_code}` : ""}
            </p>
          </div>

          {regionIndicatorsQuery.isPending && (
            <p className="text-xs text-warning">Loading country indicators…</p>
          )}
          {regionIndicatorsQuery.isError && (
            <p className="text-xs text-critical">
              Indicators unavailable: {regionIndicatorsQuery.error.message}
            </p>
          )}
          {regionIndicatorsQuery.isSuccess &&
            regionIndicatorsQuery.data.length === 0 && (
              <p className="text-xs text-text-secondary">
                No sourced indicators for {selectedRegion.region_name} yet — datasets are
                ingested country by country (see Data Sources).
              </p>
            )}
          {regionIndicatorsQuery.isSuccess && regionIndicatorsQuery.data.length > 0 && (
            <dl className="space-y-1.5 font-mono text-xs text-text-secondary">
              {regionIndicatorsQuery.data.slice(0, 5).map((indicator) => (
                <div key={indicator.variable_id} className="flex items-baseline justify-between gap-2">
                  <dt>
                    {indicator.name}{" "}
                    <span className={STATUS_CLASSES[indicator.status] ?? "text-text-secondary"}>
                      {indicator.status}
                    </span>
                  </dt>
                  <dd className="text-right text-text-primary">
                    {indicator.value} {indicator.unit}
                    <span className="block text-[10px] text-text-secondary">
                      {indicator.data_source?.dataset_name ?? "source unknown"} ·{" "}
                      {new Date(indicator.observed_at).getFullYear()}
                    </span>
                  </dd>
                </div>
              ))}
            </dl>
          )}

          <div className="flex flex-wrap gap-2 pt-1">
            <button
              type="button"
              onClick={() => setActiveSection("Understand the World")}
              className="rounded-full bg-elevated px-3 py-1.5 text-xs text-text-primary hover:bg-panel"
            >
              All indicators for {selectedRegion.region_name}
            </button>
            <button
              type="button"
              onClick={() => setActiveSection("Explore Earth")}
              className="rounded-full bg-elevated px-3 py-1.5 text-xs text-text-primary hover:bg-panel"
            >
              Explore the globe
            </button>
            <button
              type="button"
              onClick={() => setActiveSection("Simulation Studio")}
              className="rounded-full bg-scientific-blue px-3 py-1.5 text-xs font-medium text-deep-space"
            >
              Try a what-if simulation
            </button>
          </div>
          <p className="text-xs text-text-secondary">
            Tip: click a marker on the globe or search above to inspect a specific
            place or object here.
          </p>
        </div>
      )}

      {entityId === null && !selectedRegion && regionsQuery.isPending && (
        <p className="mt-2 text-sm text-warning">Loading region…</p>
      )}

      {entityId !== null && entityQuery.isPending && (
        <p className="mt-2 text-sm text-warning">Loading entity…</p>
      )}

      {entityId !== null && entityQuery.isError && (
        <div className="mt-2 text-sm">
          <p className="text-critical">Could not load this entity.</p>
          <p className="mt-1 font-mono text-xs text-text-secondary">
            {entityQuery.error.message}
          </p>
          <button
            type="button"
            onClick={() => entityQuery.refetch()}
            className="mt-2 rounded bg-elevated px-2 py-1 text-xs text-text-primary"
          >
            Retry
          </button>
        </div>
      )}

      {entityQuery.isSuccess && (
        <div className="mt-3 space-y-3">
          <div>
            <p className="text-base font-semibold">{entityQuery.data.entity_name}</p>
            <p className="text-xs text-text-secondary">
              {entityQuery.data.entity_type_name ?? entityQuery.data.entity_type_code ?? "Unknown type"}
              {entityQuery.data.layer_name ? ` · ${entityQuery.data.layer_name}` : ""}
            </p>
          </div>

          <dl className="space-y-1 font-mono text-xs text-text-secondary">
            <Row label="Status" value={entityQuery.data.data_status} className={STATUS_CLASSES[entityQuery.data.data_status]} />
            <Row label="Operational" value={entityQuery.data.operational_status} />
            {entityQuery.data.external_id && <Row label="External ID" value={entityQuery.data.external_id} />}
            {entityQuery.data.country_code && <Row label="Country" value={entityQuery.data.country_code} />}
            {entityQuery.data.administrative_region && (
              <Row label="Region" value={entityQuery.data.administrative_region} />
            )}
            {entityQuery.data.latitude !== null && entityQuery.data.longitude !== null && (
              <Row
                label="Coordinates"
                value={`${entityQuery.data.latitude}, ${entityQuery.data.longitude}`}
              />
            )}
            {entityQuery.data.last_observed_at && (
              <Row label="Last observed" value={entityQuery.data.last_observed_at} />
            )}
            {entityQuery.data.confidence_score !== null && (
              <Row label="Confidence" value={String(entityQuery.data.confidence_score)} />
            )}
          </dl>

          {entityQuery.data.description && (
            <p className="text-sm text-text-secondary">{entityQuery.data.description}</p>
          )}

          {Object.keys(entityQuery.data.attributes).length > 0 && (
            <div>
              <h3 className="text-xs font-semibold tracking-wide text-text-secondary">
                Attributes
              </h3>
              <dl className="mt-1 space-y-1 font-mono text-xs text-text-secondary">
                {Object.entries(entityQuery.data.attributes).map(([key, value]) => (
                  <Row key={key} label={key} value={String(value)} />
                ))}
              </dl>
            </div>
          )}

          <div>
            <h3 className="text-xs font-semibold tracking-wide text-text-secondary">
              Recent observations
            </h3>
            {observationsQuery.isPending && (
              <p className="mt-1 text-xs text-warning">Loading observations…</p>
            )}
            {observationsQuery.isSuccess && observationsQuery.data.length === 0 && (
              <p className="mt-1 text-xs text-text-secondary">
                No observations recorded for this entity yet.
              </p>
            )}
            {observationsQuery.isSuccess && observationsQuery.data.length > 0 && (
              <ul className="mt-1 space-y-1 font-mono text-xs text-text-secondary">
                {observationsQuery.data.map((obs) => (
                  <li key={obs.id} className="flex items-baseline justify-between gap-2">
                    <span>
                      <span className="text-text-primary">
                        {obs.value} {obs.unit}
                      </span>{" "}
                      · {obs.observed_at}
                    </span>
                    <span className={STATUS_CLASSES[obs.status] ?? "text-text-secondary"}>
                      {obs.status}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

function Row({ label, value, className }: { label: string; value: string; className?: string }) {
  return (
    <div className="flex justify-between gap-3">
      <dt>{label}</dt>
      <dd className={className ?? "text-text-primary"}>{value}</dd>
    </div>
  );
}
