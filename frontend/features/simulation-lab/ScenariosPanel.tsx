"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { LineChart, formatValue } from "@/components/line-chart";
import {
  addIntervention,
  createScenario,
  downloadScenarioExport,
  getScenarioCompare,
  getScenarioExplanation,
  getScenarioGeoImpact,
  getScenarioResults,
  getScenarioStatus,
  getScenarioUncertainty,
  getVariables,
  listInterventions,
  listScenarios,
  runScenario,
} from "@/lib/api";

const inputClass =
  "mt-1 rounded border border-border bg-elevated px-2 py-1.5 text-sm text-text-primary focus:border-scientific-blue focus:outline-none";

/**
 * Alternative Reality scenario manager (WORLDOS.md §6.2 Phase 7): create an
 * isolated scenario, add interventions, execute asynchronously, then
 * compare simulated trajectories against the no-intervention baseline.
 * Execution never touches baseline observations (§2.5).
 */
export function ScenariosPanel() {
  const queryClient = useQueryClient();
  const [selectedScenarioId, setSelectedScenarioId] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [duration, setDuration] = useState("10");
  const [targetVariableId, setTargetVariableId] = useState("");
  const [interventionType, setInterventionType] =
    useState<"percent_change" | "set_value">("percent_change");
  const [interventionValue, setInterventionValue] = useState("-20");
  const [effectiveYear, setEffectiveYear] = useState("");
  const [chartVariableCode, setChartVariableCode] = useState<string | null>(null);

  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: ({ signal }) => listScenarios(signal),
    retry: false,
  });

  const effectiveScenarioId =
    selectedScenarioId ?? scenariosQuery.data?.[0]?.id ?? null;

  const interventionsQuery = useQuery({
    queryKey: ["interventions", effectiveScenarioId],
    queryFn: ({ signal }) => listInterventions(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null,
    retry: false,
  });

  const variablesQuery = useQuery({
    queryKey: ["variables"],
    queryFn: ({ signal }) => getVariables(signal),
    retry: false,
  });

  const statusQuery = useQuery({
    queryKey: ["scenario-status", effectiveScenarioId],
    queryFn: ({ signal }) => getScenarioStatus(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null,
    retry: false,
    refetchInterval: (query) => {
      const status = query.state.data?.latest_run?.status;
      return status === "queued" || status === "running" ? 2000 : false;
    },
  });

  const completed = statusQuery.data?.latest_run?.status === "completed";

  const resultsQuery = useQuery({
    queryKey: ["scenario-results", effectiveScenarioId],
    queryFn: ({ signal }) => getScenarioResults(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null && completed,
    retry: false,
  });

  const compareQuery = useQuery({
    queryKey: ["scenario-compare", effectiveScenarioId],
    queryFn: ({ signal }) => getScenarioCompare(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null && completed,
    retry: false,
  });

  const geoImpactQuery = useQuery({
    queryKey: ["scenario-geo-impact", effectiveScenarioId],
    queryFn: ({ signal }) => getScenarioGeoImpact(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null && completed,
    retry: false,
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["scenarios"] });
    queryClient.invalidateQueries({ queryKey: ["interventions", effectiveScenarioId] });
    queryClient.invalidateQueries({ queryKey: ["scenario-status", effectiveScenarioId] });
  };

  const createMutation = useMutation({
    mutationFn: () =>
      createScenario({
        scenario_name: name.trim(),
        geographic_scope: "IN",
        simulation_duration_years: Number(duration),
      }),
    onSuccess: (scenario) => {
      setSelectedScenarioId(scenario.id);
      setName("");
      invalidate();
    },
  });

  const interventionMutation = useMutation({
    mutationFn: () =>
      addIntervention(effectiveScenarioId as string, {
        target_variable_id: targetVariableId,
        intervention_type: interventionType,
        ...(interventionType === "percent_change"
          ? { change_percentage: Number(interventionValue) }
          : { modified_value: Number(interventionValue) }),
        ...(effectiveYear.trim() ? { effective_start: effectiveYear.trim() } : {}),
      }),
    onSuccess: invalidate,
  });

  const runMutation = useMutation({
    mutationFn: () => runScenario(effectiveScenarioId as string),
    onSuccess: invalidate,
  });

  const variableCodeById = useMemo(() => {
    const map = new Map<string, string>();
    for (const variable of variablesQuery.data ?? []) map.set(variable.id, variable.variable_code);
    return map;
  }, [variablesQuery.data]);

  const resultVariables = useMemo(() => {
    const codes = new Set<string>();
    for (const row of resultsQuery.data ?? []) {
      const code = variableCodeById.get(row.variable_id);
      if (code) codes.add(code);
    }
    return [...codes].sort();
  }, [resultsQuery.data, variableCodeById]);

  const effectiveChartCode =
    chartVariableCode ?? resultVariables[0] ?? null;

  const uncertaintyQuery = useQuery({
    queryKey: ["scenario-uncertainty", effectiveScenarioId, effectiveChartCode],
    queryFn: () => getScenarioUncertainty(effectiveScenarioId as string, effectiveChartCode as string),
    enabled: effectiveScenarioId !== null && completed && effectiveChartCode !== null,
    retry: false,
  });

  const explanationQuery = useQuery({
    queryKey: ["scenario-explanation", effectiveScenarioId, effectiveChartCode],
    queryFn: ({ signal }) =>
      getScenarioExplanation(effectiveScenarioId as string, effectiveChartCode as string, signal),
    enabled: effectiveScenarioId !== null && completed && effectiveChartCode !== null,
    retry: false,
  });

  const compareVariable =
    compareQuery.data?.variables.find((v) => v.variable_code === effectiveChartCode) ?? null;

  const simPoints = (compareVariable?.years ?? [])
    .filter((p) => p.simulated !== null)
    .map((p) => ({ label: String(p.year), value: p.simulated as number }));
  const basePoints = (compareVariable?.years ?? [])
    .filter((p) => p.baseline !== null)
    .map((p) => ({ label: String(p.year), value: p.baseline as number }));

  return (
    <section className="rounded-md border border-border bg-panel p-4">
      <h2 className="text-base font-semibold">Alternative-reality scenarios</h2>
      <p className="mt-1 max-w-prose text-sm text-text-secondary">
        What would happen if electricity taxes decreased by 20%? Create a
        world, add that change, run it, and compare against the real baseline.
        Runs are asynchronous, checkpointed, and labelled SIMULATED; baseline
        observations are never modified.
      </p>

      <div className="mt-4 grid gap-4 lg:grid-cols-[280px_1fr]">
        <div className="space-y-4">
          <div>
            <h3 className="text-xs font-semibold tracking-wide text-text-secondary">Step 1 — Your alternative worlds</h3>
            {scenariosQuery.isPending && <p className="mt-1 text-xs text-warning">Loading…</p>}
            {scenariosQuery.isError && (
              <p className="mt-1 text-xs text-critical">{scenariosQuery.error.message}</p>
            )}
            {scenariosQuery.data?.length === 0 && (
              <p className="mt-1 text-xs text-text-secondary">No scenarios yet — create one below.</p>
            )}
            <ul className="mt-2 space-y-1">
              {scenariosQuery.data?.map((scenario) => (
                <li key={scenario.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedScenarioId(scenario.id)}
                    aria-pressed={scenario.id === effectiveScenarioId}
                    className={`w-full rounded px-2 py-1.5 text-left ${
                      scenario.id === effectiveScenarioId
                        ? "bg-elevated text-text-primary"
                        : "text-text-secondary hover:bg-elevated/60 hover:text-text-primary"
                    }`}
                  >
                    <span className="block truncate text-sm">{scenario.scenario_name}</span>
                    <span className="block font-mono text-xs text-text-secondary">
                      {scenario.geographic_scope} · {scenario.simulation_duration ?? "—"}y ·{" "}
                      {scenario.simulation_status}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <form
            onSubmit={(event) => {
              event.preventDefault();
              createMutation.mutate();
            }}
            className="space-y-2"
          >
            <h3 className="text-xs font-semibold tracking-wide text-text-secondary">Create a world</h3>
            <input
              aria-label="Scenario name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="e.g. Electricity tax cut −20%"
              className={`${inputClass} w-full`}
              required
            />
            <input
              aria-label="Duration years"
              type="number"
              min={1}
              max={50}
              value={duration}
              onChange={(event) => setDuration(event.target.value)}
              className={`${inputClass} w-full`}
            />
            <button
              type="submit"
              disabled={createMutation.isPending || !name.trim()}
              className="rounded bg-scientific-blue px-3 py-1.5 text-sm font-medium text-deep-space disabled:opacity-60"
            >
              {createMutation.isPending ? "Creating…" : "Create scenario"}
            </button>
            {createMutation.isError && (
              <p className="font-mono text-xs text-critical">{createMutation.error.message}</p>
            )}
          </form>
        </div>

        <div className="space-y-4">
          {effectiveScenarioId === null && (
            <p className="text-sm text-text-secondary">
              Create a scenario to add interventions and run it.
            </p>
          )}

          {effectiveScenarioId !== null && (
            <>
              <div>
                <h3 className="text-xs font-semibold tracking-wide text-text-secondary">
                  Step 2 — Add a what-if change
                </h3>
                {interventionsQuery.data?.length === 0 && (
                  <p className="mt-1 text-xs text-text-secondary">
                    None yet — a run with no interventions reproduces the baseline trajectory.
                  </p>
                )}
                <ul className="mt-1 space-y-1 font-mono text-xs text-text-secondary">
                  {interventionsQuery.data?.map((intervention) => (
                    <li key={intervention.id}>
                      {intervention.target_variable_code}: {intervention.intervention_type}{" "}
                      {intervention.change_percentage !== null
                        ? `${intervention.change_percentage}%`
                        : intervention.modified_value}
                      {intervention.effective_start
                        ? ` from ${intervention.effective_start}`
                        : ""}
                      {intervention.original_value !== null
                        ? ` (baseline ${intervention.original_value})`
                        : ""}
                    </li>
                  ))}
                </ul>

                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    interventionMutation.mutate();
                  }}
                  className="mt-3 flex flex-wrap items-end gap-2"
                >
                  <select
                    aria-label="Target variable"
                    value={targetVariableId}
                    onChange={(event) => setTargetVariableId(event.target.value)}
                    className={`${inputClass} font-mono`}
                    required
                  >
                    <option value="">Select variable…</option>
                    {variablesQuery.data?.map((variable) => (
                      <option key={variable.id} value={variable.id}>
                        {variable.variable_code}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label="Intervention type"
                    value={interventionType}
                    onChange={(event) =>
                      setInterventionType(event.target.value as "percent_change" | "set_value")
                    }
                    className={inputClass}
                  >
                    <option value="percent_change">Percent change</option>
                    <option value="set_value">Set value</option>
                  </select>
                  <input
                    aria-label="Intervention value"
                    type="number"
                    step="any"
                    value={interventionValue}
                    onChange={(event) => setInterventionValue(event.target.value)}
                    className={`${inputClass} w-28 font-mono`}
                    required
                  />
                  <input
                    aria-label="Effective start year"
                    type="text"
                    value={effectiveYear}
                    onChange={(event) => setEffectiveYear(event.target.value)}
                    placeholder="From year (opt.)"
                    className={`${inputClass} w-32 font-mono`}
                  />
                  <button
                    type="submit"
                    disabled={interventionMutation.isPending || !targetVariableId}
                    className="rounded bg-elevated px-3 py-1.5 text-sm text-text-primary disabled:opacity-60"
                  >
                    Add intervention
                  </button>
                </form>
                {interventionMutation.isError && (
                  <p className="mt-1 font-mono text-xs text-critical">
                    {interventionMutation.error.message}
                  </p>
                )}
              </div>

              <div className="flex items-center gap-3">
                <span className="text-xs font-semibold tracking-wide text-text-secondary">
                  Step 3 — Run &amp; compare
                </span>
                <button
                  type="button"
                  onClick={() => runMutation.mutate()}
                  disabled={
                    runMutation.isPending ||
                    statusQuery.data?.latest_run?.status === "running" ||
                    statusQuery.data?.latest_run?.status === "queued"
                  }
                  className="rounded bg-scientific-blue px-3 py-1.5 text-sm font-medium text-deep-space disabled:opacity-60"
                >
                  {runMutation.isPending ? "Queuing…" : "Run scenario"}
                </button>
                <p
                  className={`font-mono text-xs ${
                    statusQuery.data?.latest_run?.status === "running" ||
                    statusQuery.data?.latest_run?.status === "queued"
                      ? "pulse-soft text-cyan-accent"
                      : "text-text-secondary"
                  }`}
                >
                  Status: {statusQuery.data?.scenario_status ?? "…"}
                  {statusQuery.data?.latest_run?.checkpoint_reference
                    ? ` · checkpoint ${statusQuery.data.latest_run.checkpoint_reference}`
                    : ""}
                  {statusQuery.data?.latest_run?.error_message
                    ? ` · ${statusQuery.data.latest_run.error_message}`
                    : ""}
                </p>
              </div>
              {runMutation.isError && (
                <p className="font-mono text-xs text-critical">{runMutation.error.message}</p>
              )}

              {completed && compareVariable && (
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <label htmlFor="scenario-chart-variable" className="text-xs text-text-secondary">
                      Variable
                    </label>
                    <select
                      id="scenario-chart-variable"
                      value={effectiveChartCode ?? ""}
                      onChange={(event) => setChartVariableCode(event.target.value)}
                      className={`${inputClass} font-mono`}
                    >
                      {resultVariables.map((code) => (
                        <option key={code} value={code}>
                          {code}
                        </option>
                      ))}
                    </select>
                  </div>
                  <LineChart
                    points={simPoints}
                    unit={compareVariable.unit ?? "unitless"}
                    comparePoints={basePoints}
                    band={(uncertaintyQuery.data?.band ?? []).map((point) => ({
                      label: String(point.year),
                      minimum: point.minimum,
                      maximum: point.maximum,
                    }))}
                  />
                  {uncertaintyQuery.isPending && (
                    <p className="font-mono text-xs text-warning">Computing uncertainty sweep…</p>
                  )}
                  {uncertaintyQuery.data && (
                    <p className="font-mono text-xs text-text-secondary">
                      Sensitivity band: {uncertaintyQuery.data.note}
                    </p>
                  )}
                  <div className="overflow-x-auto">
                    <table className="w-full font-mono text-xs text-text-secondary">
                      <thead>
                        <tr className="text-left">
                          <th className="py-1 pr-4">Year</th>
                          <th className="py-1 pr-4">Baseline</th>
                          <th className="py-1 pr-4">Simulated</th>
                          <th className="py-1">Diff %</th>
                        </tr>
                      </thead>
                      <tbody>
                        {compareVariable.years.map((point) => (
                          <tr key={point.year} className="border-t border-border">
                            <td className="py-1 pr-4 text-text-primary">{point.year}</td>
                            <td className="py-1 pr-4">
                              {point.baseline !== null ? formatValue(point.baseline) : "—"}
                            </td>
                            <td className="py-1 pr-4">
                              {point.simulated !== null ? formatValue(point.simulated) : "—"}
                            </td>
                            <td className="py-1">
                              {point.percent_diff !== null ? `${formatValue(point.percent_diff)}%` : "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {explanationQuery.data && (
                    <div className="rounded border border-border bg-elevated/50 p-3">
                      <h4 className="text-xs font-semibold tracking-wide text-text-secondary">
                        Why {effectiveChartCode} changes
                      </h4>
                      <p className="mt-1 text-sm text-text-primary">{explanationQuery.data.summary}</p>
                      <ul className="mt-2 list-disc space-y-1 pl-5 font-mono text-xs text-text-secondary">
                        {explanationQuery.data.chains.map((chain, index) => (
                          <li key={`${chain.path.join(">")}-${index}`}>{chain.explanation}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {explanationQuery.isError && (
                    <p className="font-mono text-xs text-critical">
                      Explanation unavailable: {explanationQuery.error.message}
                    </p>
                  )}

                  {geoImpactQuery.data && (
                    <p className="font-mono text-xs text-text-secondary">
                      Region {geoImpactQuery.data.region_code}:{" "}
                      {geoImpactQuery.data.impacted_variables
                        .map(
                          (v) =>
                            `${v.variable_code} ${v.peak_percent_diff !== null ? `${formatValue(v.peak_percent_diff)}%` : "—"}`,
                        )
                        .join(" · ")}
                      . {geoImpactQuery.data.note}
                    </p>
                  )}

                  <div className="flex flex-wrap gap-2">
                    {(
                      [
                        ["json", "Export JSON"],
                        ["csv", "Export CSV"],
                        ["report", "Research report (.md)"],
                      ] as const
                    ).map(([kind, label]) => (
                      <button
                        key={kind}
                        type="button"
                        onClick={() =>
                          downloadScenarioExport(effectiveScenarioId as string, kind).catch(
                            () => undefined,
                          )
                        }
                        className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-text-primary hover:bg-panel"
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </section>
  );
}
