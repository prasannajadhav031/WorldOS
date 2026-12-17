"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { LineChart, formatValue } from "@/components/line-chart";
import { getModelVersions, getModels, listRegions, validateModel } from "@/lib/api";

import { DependencyPanel } from "./DependencyPanel";
import { ScenariosPanel } from "./ScenariosPanel";

/**
 * Simulation Lab — Phase 5 surface (WORLDOS.md §3.4 Screen 09 precursor):
 * model registry browser + historical backtest validation. This is NOT the
 * Phase 7 alternative-reality workspace: no scenarios can be created here
 * yet, and validation output is a fit diagnostic for uncalibrated v1
 * models, labelled SIMULATED wherever it is persisted (§7.2.9).
 */
export function SimulationLab() {
  const [selectedModelId, setSelectedModelId] = useState<string | null>(null);
  const [selectedRegionCode, setSelectedRegionCode] = useState<string>("IN");

  const modelsQuery = useQuery({
    queryKey: ["models"],
    queryFn: ({ signal }) => getModels(signal),
    retry: false,
  });

  const regionsQuery = useQuery({
    queryKey: ["regions"],
    queryFn: ({ signal }) => listRegions(signal),
    retry: false,
  });

  const effectiveModel =
    modelsQuery.data?.find((model) => model.id === selectedModelId) ??
    modelsQuery.data?.find((model) => model.model_code === "electricity_demand_model") ??
    modelsQuery.data?.[0] ??
    null;

  const versionsQuery = useQuery({
    queryKey: ["model-versions", effectiveModel?.id],
    queryFn: ({ signal }) => getModelVersions(effectiveModel?.id as string, signal),
    enabled: effectiveModel !== null,
    retry: false,
  });

  const latestVersion = versionsQuery.data?.[versionsQuery.data.length - 1] ?? null;

  const validationMutation = useMutation({
    mutationFn: () => validateModel(effectiveModel?.id as string, selectedRegionCode),
  });

  const report = validationMutation.data ?? null;
  const chartPoints = (report?.comparisons ?? []).map((point) => ({
    label: String(point.year),
    value: point.modeled,
  }));
  const comparePoints = (report?.comparisons ?? []).map((point) => ({
    label: String(point.year),
    value: point.observed,
  }));

  return (
    <div className="space-y-6 overflow-y-auto">
      <div>
        <h1 className="text-xl font-semibold">Simulation Studio</h1>
        <p className="mt-1 max-w-prose text-sm text-text-secondary">
          Registered domain models (Phase 5) and their historical backtest
          validation against ingested observations. Scenario-based
          alternative realities arrive in Phase 7 — nothing here is a
          forecast.
        </p>
      </div>

      {modelsQuery.isPending && <p className="text-sm text-warning">Loading models…</p>}
      {modelsQuery.isError && (
        <p className="text-sm text-critical">Could not load models: {modelsQuery.error.message}</p>
      )}

      <DependencyPanel />

      {effectiveModel && (
        <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
          <section className="rounded-md border border-border bg-panel p-3">
            <h2 className="text-xs font-semibold tracking-wide text-text-secondary">Models</h2>
            <ul className="mt-2 space-y-1">
              {modelsQuery.data?.map((model) => (
                <li key={model.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedModelId(model.id);
                      validationMutation.reset();
                    }}
                    aria-pressed={model.id === effectiveModel.id}
                    className={`w-full rounded px-2 py-1.5 text-left ${
                      model.id === effectiveModel.id
                        ? "bg-elevated text-text-primary"
                        : "text-text-secondary hover:bg-elevated/60 hover:text-text-primary"
                    }`}
                  >
                    <span className="block text-sm">{model.model_name}</span>
                    <span className="block font-mono text-xs text-text-secondary">
                      {model.model_code} · {model.model_category}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>

          <div className="space-y-4">
            <section className="rounded-md border border-border bg-panel p-4">
              <h2 className="text-base font-semibold">{effectiveModel.model_name}</h2>
              {effectiveModel.description && (
                <p className="mt-1 text-sm text-text-secondary">{effectiveModel.description}</p>
              )}
              {versionsQuery.isPending && (
                <p className="mt-2 text-sm text-warning">Loading versions…</p>
              )}
              {versionsQuery.isError && (
                <p className="mt-2 text-sm text-critical">
                  Could not load versions: {versionsQuery.error.message}
                </p>
              )}
              {latestVersion && (
                <div className="mt-3 space-y-3">
                  <p className="font-mono text-xs text-text-secondary">
                    Latest version {latestVersion.version_number} ·{" "}
                    {latestVersion.supported_resolution ?? "resolution unspecified"}
                  </p>
                  {latestVersion.formulation && (
                    <p className="font-mono text-xs text-cyan-accent">{latestVersion.formulation}</p>
                  )}
                  <div>
                    <h3 className="text-xs font-semibold tracking-wide text-text-secondary">
                      Parameters (registry defaults)
                    </h3>
                    <ul className="mt-1 divide-y divide-border font-mono text-xs">
                      {latestVersion.parameters.map((parameter) => (
                        <li key={parameter.parameter_name} className="flex justify-between py-1">
                          <span className="text-text-primary">{parameter.parameter_name}</span>
                          <span className="text-text-secondary">
                            {formatValue(Number(parameter.default_value))}{" "}
                            {parameter.unit ?? ""}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  {latestVersion.assumptions && latestVersion.assumptions.length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold tracking-wide text-text-secondary">
                        Assumptions
                      </h3>
                      <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-text-secondary">
                        {latestVersion.assumptions.map((assumption) => (
                          <li key={assumption}>{assumption}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {latestVersion.known_limitations && (
                    <p className="text-xs text-warning">
                      Known limitations: {latestVersion.known_limitations}
                    </p>
                  )}
                </div>
              )}
            </section>

            <section className="rounded-md border border-border bg-panel p-4">
              <div className="flex flex-wrap items-end gap-3">
                <div>
                  <label htmlFor="validation-region" className="block text-xs text-text-secondary">
                    Region
                  </label>
                  <select
                    id="validation-region"
                    value={selectedRegionCode}
                    onChange={(event) => setSelectedRegionCode(event.target.value)}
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
                  onClick={() => validationMutation.mutate()}
                  disabled={validationMutation.isPending}
                  className="rounded bg-scientific-blue px-3 py-1.5 text-sm font-medium text-deep-space disabled:opacity-60"
                >
                  {validationMutation.isPending ? "Validating…" : "Run historical validation"}
                </button>
              </div>

              {validationMutation.isError && (
                <p className="mt-3 text-sm text-critical">
                  Validation failed: {validationMutation.error.message}
                </p>
              )}

              {report && (
                <div className="mt-4 space-y-4">
                  <p className="font-mono text-xs text-text-secondary">
                    Run {report.run_id} · v{report.version_number} · {report.region_code} ·{" "}
                    <span className="text-cyan-accent">{report.status}</span> — backtest
                    diagnostic, not a forecast
                  </p>

                  {report.metrics ? (
                    <div className="grid gap-3 sm:grid-cols-5">
                      <Metric label="Years compared" value={String(report.metrics.observations_compared ?? "—")} />
                      <Metric label="MAPE %" value={formatMetric(report.metrics.mape_percent)} />
                      <Metric label="MAE" value={formatMetric(report.metrics.mae)} />
                      <Metric label="RMSE" value={formatMetric(report.metrics.rmse)} />
                      <Metric label="Bias %" value={formatMetric(report.metrics.bias_percent)} />
                    </div>
                  ) : (
                    <p className="text-sm text-warning">
                      No fit metrics: no observed comparator series is ingested for this
                      output yet (see warnings below). Modelled results are persisted as
                      SIMULATED.
                    </p>
                  )}

                  {chartPoints.length > 0 && (
                    <LineChart points={chartPoints} unit={report.metrics ? "modelled units" : "modelled"} comparePoints={comparePoints} />
                  )}

                  {report.comparisons.length > 0 && (
                    <div className="overflow-x-auto">
                      <table className="w-full font-mono text-xs text-text-secondary">
                        <thead>
                          <tr className="text-left">
                            <th className="py-1 pr-4">Year</th>
                            <th className="py-1 pr-4">Observed</th>
                            <th className="py-1 pr-4">Modeled</th>
                            <th className="py-1">Error %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {report.comparisons.map((point) => (
                            <tr key={point.year} className="border-t border-border">
                              <td className="py-1 pr-4 text-text-primary">{point.year}</td>
                              <td className="py-1 pr-4">{formatValue(point.observed)}</td>
                              <td className="py-1 pr-4">{formatValue(point.modeled)}</td>
                              <td className="py-1">{formatValue(point.error_percent)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {report.warnings.length > 0 && (
                    <ul className="list-disc space-y-1 pl-5 text-xs text-warning">
                      {report.warnings.map((warning) => (
                        <li key={warning}>{warning}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </section>
          </div>
        </div>
      )}

      <ScenariosPanel />
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-border bg-elevated px-3 py-2">
      <p className="text-[11px] tracking-wide text-text-secondary">{label}</p>
      <p className="mt-0.5 font-mono text-base text-text-primary">{value}</p>
    </div>
  );
}

function formatMetric(value: number | undefined): string {
  return value === undefined ? "—" : formatValue(value);
}
