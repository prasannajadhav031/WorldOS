"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { DataSourcesPanel } from "@/components/data-sources-panel";
import { LineChart, formatValue } from "@/components/line-chart";
import {
  getIndicatorSeries,
  getRegionalIndicators,
  listRegions,
} from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

const STATUS_CLASSES: Record<string, string> = {
  OBSERVED: "border-world-green text-world-green",
  ESTIMATED: "border-warning text-warning",
  SIMULATED: "border-cyan-accent text-cyan-accent",
  UNKNOWN: "border-border text-text-secondary",
};

/**
 * World Intelligence (WORLDOS.md §3.4 Screen 06, Phase 4): latest sourced
 * indicators per region with §4.7 provenance (value, unit, date, status,
 * source), historical chart for the selected variable, regional filtering,
 * and the dataset catalogue. Empty states are explicit — an indicator with
 * no observations yet is explained, never filled with a placeholder number.
 */
const INDICATOR_EXPLAINERS: Record<string, string> = {
  population_count: "How many people live here, in total.",
  gdp_billion_usd: "Size of the economy, in billions of US dollars per year.",
  inflation_percent: "How fast consumer prices are rising each year, in percent.",
  unemployment_percent: "Share of the labour force without work, in percent.",
  forest_cover_percent: "Share of land covered by forest, in percent.",
  pm25_concentration_ug_m3: "Fine-particle air pollution people breathe, in micrograms per cubic metre.",
  urban_population_percent: "Share of people living in urban areas, in percent.",
  population_density_per_km2: "People per square kilometre of land.",
  electricity_generation_gwh: "Electricity generated, in gigawatt-hours (billion kWh).",
};

export function WorldIntelligence() {
  const selectedRegionCode = useShellStore((state) => state.selectedRegionCode);
  const setSelectedRegionCode = useShellStore((state) => state.setSelectedRegionCode);
  const [selectedVariableId, setSelectedVariableId] = useState<string | null>(null);

  const regionsQuery = useQuery({
    queryKey: ["regions"],
    queryFn: ({ signal }) => listRegions(signal),
    retry: false,
  });

  // Shared region selection (store): Explorer/inspector stay in sync.
  const preferredRegion =
    regionsQuery.data?.find((region) => region.region_code === selectedRegionCode) ??
    regionsQuery.data?.find((region) => region.region_code === "IN") ??
    regionsQuery.data?.[0];
  const effectiveRegionId = preferredRegion?.id ?? null;

  const indicatorsQuery = useQuery({
    queryKey: ["regional-indicators", effectiveRegionId],
    queryFn: ({ signal }) => getRegionalIndicators(effectiveRegionId as string, signal),
    enabled: effectiveRegionId !== null,
    retry: false,
  });

  const effectiveVariableId =
    selectedVariableId ?? indicatorsQuery.data?.[0]?.variable_id ?? null;

  const seriesQuery = useQuery({
    queryKey: ["indicator-series", effectiveRegionId, effectiveVariableId],
    queryFn: ({ signal }) =>
      getIndicatorSeries(effectiveRegionId as string, effectiveVariableId as string, signal),
    enabled: effectiveRegionId !== null && effectiveVariableId !== null,
    retry: false,
  });

  const selectedIndicator =
    indicatorsQuery.data?.find((i) => i.variable_id === effectiveVariableId) ?? null;

  const chartPoints = (seriesQuery.data?.points ?? []).map((point) => ({
    label: new Date(point.observed_at).getFullYear().toString(),
    value: point.value,
  }));

  return (
    <div className="space-y-6 overflow-y-auto">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Understand the World</h1>
          <p className="mt-1 max-w-prose text-sm text-text-secondary">
            Latest sourced indicators with unit, date, status, and provider.
            ESTIMATED means a compiled estimate from the named source — never
            presented as a direct observation.
          </p>
        </div>
        <div>
          <label htmlFor="intelligence-region" className="block text-xs text-text-secondary">
            Region
          </label>
          <select
            id="intelligence-region"
            value={preferredRegion?.region_code ?? ""}
            onChange={(event) => {
              setSelectedRegionCode(event.target.value);
              setSelectedVariableId(null);
            }}
            className="mt-1 rounded border border-border bg-panel px-2 py-1.5 text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          >
            {regionsQuery.isPending && <option value="">Loading regions…</option>}
            {regionsQuery.data?.map((region) => (
              <option key={region.id} value={region.region_code}>
                {region.region_name} ({region.region_code})
              </option>
            ))}
          </select>
        </div>
      </div>

      {regionsQuery.isError && (
        <p className="text-sm text-critical">Could not load regions: {regionsQuery.error.message}</p>
      )}

      {indicatorsQuery.isPending && effectiveRegionId !== null && (
        <p className="text-sm text-warning">Loading indicators…</p>
      )}
      {indicatorsQuery.isError && (
        <p className="text-sm text-critical">
          Could not load indicators: {indicatorsQuery.error.message}
        </p>
      )}
      {indicatorsQuery.isSuccess && indicatorsQuery.data.length === 0 && (
        <p className="rounded-md border border-border bg-panel p-4 text-sm text-text-secondary">
          No indicators recorded for this region yet. Indicators appear here
          after a catalogue dataset is ingested (Phase 4 connectors:
          World Bank WDI and Ember electricity data for India) — values are
          never invented to fill this grid.
        </p>
      )}

      {indicatorsQuery.isSuccess && indicatorsQuery.data.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {indicatorsQuery.data.map((indicator) => (
            <button
              key={indicator.variable_id}
              type="button"
              onClick={() => setSelectedVariableId(indicator.variable_id)}
              aria-pressed={indicator.variable_id === effectiveVariableId}
              className={`rounded-md border bg-panel p-4 text-left hover:bg-elevated/60 ${
                indicator.variable_id === effectiveVariableId
                  ? "border-scientific-blue"
                  : "border-border"
              }`}
            >
              <span className="block text-xs tracking-wide text-text-secondary">
                {indicator.name}
              </span>
              {INDICATOR_EXPLAINERS[indicator.variable_code] && (
                <span className="mt-0.5 block text-[11px] leading-snug text-text-secondary">
                  {INDICATOR_EXPLAINERS[indicator.variable_code]}
                </span>
              )}
              <span className="mt-1 block font-mono text-xl text-text-primary">
                {formatValue(indicator.value)}{" "}
                <span className="text-sm text-text-secondary">{indicator.unit}</span>
              </span>
              <span className="mt-2 flex items-center justify-between gap-2">
                <span
                  className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${STATUS_CLASSES[indicator.status] ?? STATUS_CLASSES.UNKNOWN}`}
                >
                  {indicator.status}
                </span>
                <span className="font-mono text-xs text-text-secondary">
                  {new Date(indicator.observed_at).getFullYear()}
                </span>
              </span>
              <span className="mt-1 block truncate font-mono text-xs text-text-secondary">
                {indicator.data_source?.dataset_name ?? "source unknown"}
              </span>
            </button>
          ))}
        </div>
      )}

      {selectedIndicator && (
        <section className="rounded-md border border-border bg-panel p-4">
          <h2 className="text-sm font-semibold">
            {selectedIndicator.name}{" "}
            <span className="font-mono text-xs font-normal text-text-secondary">
              ({selectedIndicator.variable_code}) · {selectedIndicator.unit}
            </span>
          </h2>
          {seriesQuery.isPending && <p className="mt-2 text-sm text-warning">Loading history…</p>}
          {seriesQuery.isError && (
            <p className="mt-2 text-sm text-critical">
              Could not load history: {seriesQuery.error.message}
            </p>
          )}
          {seriesQuery.isSuccess && (
            <div className="mt-3">
              <LineChart points={chartPoints} unit={selectedIndicator.unit} />
              <p className="mt-2 font-mono text-xs text-text-secondary">
                Source: {selectedIndicator.data_source?.provider_name ?? "unknown"} —{" "}
                {selectedIndicator.data_source?.dataset_name ?? "unknown dataset"}
                {selectedIndicator.data_source?.licence
                  ? ` · ${selectedIndicator.data_source.licence}`
                  : ""}
              </p>
            </div>
          )}
        </section>
      )}

      <DataSourcesPanel />
    </div>
  );
}
