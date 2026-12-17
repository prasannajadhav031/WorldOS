"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { formatValue } from "@/components/line-chart";
import { getScenarioTimeline, listScenarios } from "@/lib/api";

const KIND_STYLES: Record<string, string> = {
  intervention: "border-scientific-blue text-scientific-blue",
  first_deviation: "border-cyan-accent text-cyan-accent",
  peak_deviation: "border-warning text-warning",
  run_completed: "border-world-green text-world-green",
};

/**
 * Impact timeline (WORLDOS.md §3.4 Screen 12, Phase 8): chronological
 * intervention → deviation → peak events for a completed scenario, derived
 * from its baseline comparison. Historical/observed and simulated periods
 * are never visually merged — every event here is from a SIMULATED run.
 */
export function TimelineView() {
  const [selectedScenarioId, setSelectedScenarioId] = useState<string | null>(null);

  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: ({ signal }) => listScenarios(signal),
    retry: false,
  });

  const completedScenarios = (scenariosQuery.data ?? []).filter(
    (scenario) => scenario.simulation_status === "completed",
  );
  const effectiveScenarioId =
    selectedScenarioId ??
    completedScenarios.find((scenario) => scenario.id === selectedScenarioId)?.id ??
    completedScenarios[0]?.id ??
    null;

  const timelineQuery = useQuery({
    queryKey: ["scenario-timeline", effectiveScenarioId],
    queryFn: ({ signal }) => getScenarioTimeline(effectiveScenarioId as string, signal),
    enabled: effectiveScenarioId !== null,
    retry: false,
  });

  return (
    <div className="space-y-6 overflow-y-auto">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Impact timeline</h1>
          <p className="mt-1 max-w-prose text-sm text-text-secondary">
            When interventions bite and where impacts peak, per completed
            scenario. All events are from SIMULATED runs compared against
            their no-intervention baselines.
          </p>
        </div>
        <div>
          <label htmlFor="timeline-scenario" className="block text-xs text-text-secondary">
            Scenario
          </label>
          <select
            id="timeline-scenario"
            value={effectiveScenarioId ?? ""}
            onChange={(event) => setSelectedScenarioId(event.target.value)}
            className="mt-1 max-w-xs rounded border border-border bg-panel px-2 py-1.5 text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
          >
            {completedScenarios.length === 0 && <option value="">No completed scenarios</option>}
            {completedScenarios.map((scenario) => (
              <option key={scenario.id} value={scenario.id}>
                {scenario.scenario_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {scenariosQuery.isPending && <p className="text-sm text-warning">Loading scenarios…</p>}
      {scenariosQuery.isError && (
        <p className="text-sm text-critical">
          Could not load scenarios: {scenariosQuery.error.message}
        </p>
      )}
      {scenariosQuery.isSuccess && completedScenarios.length === 0 && (
        <p className="rounded-md border border-border bg-panel p-4 text-sm text-text-secondary">
          No completed scenario runs yet. Run a scenario in the Simulation Studio
          first — its impact timeline will appear here.
        </p>
      )}

      {timelineQuery.isPending && effectiveScenarioId !== null && (
        <p className="text-sm text-warning">Loading timeline…</p>
      )}
      {timelineQuery.isError && (
        <p className="text-sm text-critical">
          Could not load timeline: {timelineQuery.error.message}
        </p>
      )}

      {timelineQuery.isSuccess && (
        <div className="space-y-6">
          <ol className="relative space-y-4 border-l border-border pl-6">
            {timelineQuery.data.events.map((event, index) => (
              <li key={`${event.year}-${event.kind}-${event.variable_code ?? "run"}-${index}`} className="relative">
                <span
                  aria-hidden
                  className={`absolute -left-[29px] top-1 h-2.5 w-2.5 rounded-full border-2 bg-deep-space ${KIND_STYLES[event.kind] ?? "border-border"}`}
                />
                <p className="font-mono text-xs text-text-secondary">
                  {event.year} · <span className={KIND_STYLES[event.kind] ?? "text-text-secondary"}>{event.kind.replaceAll("_", " ")}</span>
                  {event.variable_code ? ` · ${event.variable_code}` : ""}
                </p>
                <p className="text-sm text-text-primary">{event.description}</p>
              </li>
            ))}
          </ol>

          <div>
            <h2 className="text-sm font-semibold">Peak deviations by variable</h2>
            <div className="mt-2 flex flex-wrap gap-2">
              {timelineQuery.data.variables
                .filter((variable) => variable.peak_percent_diff !== null)
                .map((variable) => (
                  <span
                    key={variable.variable_code}
                    className="rounded border border-border bg-panel px-2 py-1 font-mono text-xs text-text-primary"
                  >
                    {variable.variable_code}:{" "}
                    <span className={variable.peak_percent_diff !== null && variable.peak_percent_diff < 0 ? "text-warning" : "text-world-green"}>
                      {variable.peak_percent_diff !== null
                        ? `${formatValue(variable.peak_percent_diff)}%`
                        : "—"}
                    </span>{" "}
                    in {variable.peak_year ?? "—"}
                  </span>
                ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
