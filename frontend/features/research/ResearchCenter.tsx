"use client";

import { useMutation, useQueries, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { formatValue } from "@/components/line-chart";
import {
  calibrateModel,
  getDataQualityReport,
  getModelVersions,
  getModels,
  getPerformanceReport,
  getReproducibility,
  getSecurityReport,
  getSensitivity,
  runBacktest,
  type ReliabilityCheck,
} from "@/lib/api";

const STATUS_TEXT: Record<string, string> = {
  pass: "text-world-green",
  warn: "text-warning",
  fail: "text-critical",
};

/**
 * Research Center (WORLDOS.md §3.4 Screen 13, Phase 9): model performance
 * dashboard, holdout backtesting, calibration (mints new model versions),
 * sensitivity analysis, reproducibility checks, and the data-quality /
 * performance / security reliability reports. Metrics are diagnostics over
 * uncalibrated v1 parameters unless a calibration/backtest says otherwise —
 * the UI says so wherever numbers appear.
 */
export function ResearchCenter() {
  const [selectedModelId, setSelectedModelId] = useState<string | null>(null);
  const [holdoutYear, setHoldoutYear] = useState("2015");

  const modelsQuery = useQuery({
    queryKey: ["models"],
    queryFn: ({ signal }) => getModels(signal),
    retry: false,
  });

  const effectiveModel =
    modelsQuery.data?.find((model) => model.id === selectedModelId) ??
    modelsQuery.data?.find((model) => model.model_code === "electricity_demand_model") ??
    modelsQuery.data?.[0] ??
    null;

  const versionsQueries = useQueries({
    queries: (modelsQuery.data ?? []).map((model) => ({
      queryKey: ["model-versions", model.id],
      queryFn: ({ signal }: { signal?: AbortSignal }) => getModelVersions(model.id, signal),
      retry: false,
    })),
  });

  const backtestMutation = useMutation({
    mutationFn: () => runBacktest(effectiveModel?.id as string, Number(holdoutYear)),
  });
  const calibrateMutation = useMutation({
    mutationFn: () => calibrateModel(effectiveModel?.id as string),
  });
  const sensitivityMutation = useMutation({
    mutationFn: () => getSensitivity(effectiveModel?.id as string),
  });
  const reproducibilityMutation = useMutation({
    mutationFn: () => getReproducibility(effectiveModel?.id as string),
  });

  const dataQualityQuery = useQuery({
    queryKey: ["validation-data-quality"],
    queryFn: ({ signal }) => getDataQualityReport(signal),
    retry: false,
  });
  const performanceQuery = useQuery({
    queryKey: ["validation-performance"],
    queryFn: ({ signal }) => getPerformanceReport(signal),
    retry: false,
  });
  const securityQuery = useQuery({
    queryKey: ["validation-security"],
    queryFn: ({ signal }) => getSecurityReport(signal),
    retry: false,
  });

  return (
    <div className="space-y-6 overflow-y-auto">
      <div>
        <h1 className="text-xl font-semibold">Research &amp; Reliability</h1>
        <p className="mt-1 max-w-prose text-sm text-text-secondary">
          Model performance, holdout backtests, calibration, sensitivity and
          reproducibility checks, plus reliability reports. Fit metrics are
          diagnostics for uncalibrated v1 parameters — not validity claims.
        </p>
      </div>

      {modelsQuery.isError && (
        <p className="text-sm text-critical">Could not load models: {modelsQuery.error.message}</p>
      )}

      <section>
        <h2 className="text-sm font-semibold tracking-wide text-text-secondary">
          Model performance dashboard
        </h2>
        <div className="mt-2 grid gap-3 md:grid-cols-2">
          {modelsQuery.data?.map((model, index) => {
            const versions = versionsQueries[index]?.data ?? [];
            const latest = versions[versions.length - 1];
            const metrics = (latest?.validation_metrics ?? {}) as Record<string, unknown>;
            const mape = metrics.in_sample_mape_percent as number | undefined;
            const backtest = metrics.backtest as { metrics?: { mape_percent?: number } } | undefined;
            return (
              <button
                key={model.id}
                type="button"
                onClick={() => setSelectedModelId(model.id)}
                aria-pressed={model.id === effectiveModel?.id}
                className={`rounded-md border bg-panel p-3 text-left hover:bg-elevated/60 ${
                  model.id === effectiveModel?.id ? "border-scientific-blue" : "border-border"
                }`}
              >
                <span className="block text-sm font-medium text-text-primary">{model.model_name}</span>
                <span className="block font-mono text-xs text-text-secondary">
                  {model.model_code} · {latest ? `v${latest.version_number}` : "no versions"}
                </span>
                <span className="mt-1 block font-mono text-xs text-text-secondary">
                  {mape !== undefined
                    ? `in-sample MAPE ${formatValue(mape)}%`
                    : backtest?.metrics?.mape_percent !== undefined
                      ? `holdout MAPE ${formatValue(backtest.metrics.mape_percent)}%`
                      : "no fit evidence yet (uncalibrated)"}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      {effectiveModel && (
        <section className="rounded-md border border-border bg-panel p-4">
          <h2 className="text-sm font-semibold">
            Validate: <span className="font-mono">{effectiveModel.model_code}</span>
          </h2>
          <div className="mt-3 flex flex-wrap items-end gap-2">
            <div>
              <label htmlFor="holdout-year" className="block text-xs text-text-secondary">
                Holdout from year
              </label>
              <input
                id="holdout-year"
                type="number"
                value={holdoutYear}
                onChange={(event) => setHoldoutYear(event.target.value)}
                className="mt-1 w-28 rounded border border-border bg-elevated px-2 py-1.5 font-mono text-sm text-text-primary focus:border-scientific-blue focus:outline-none"
              />
            </div>
            <ActionButton
              label="Run holdout backtest"
              pending={backtestMutation.isPending}
              onClick={() => backtestMutation.mutate()}
            />
            <ActionButton
              label="Calibrate (new version)"
              pending={calibrateMutation.isPending}
              onClick={() => calibrateMutation.mutate()}
            />
            <ActionButton
              label="Sensitivity sweep"
              pending={sensitivityMutation.isPending}
              onClick={() => sensitivityMutation.mutate()}
            />
            <ActionButton
              label="Reproducibility check"
              pending={reproducibilityMutation.isPending}
              onClick={() => reproducibilityMutation.mutate()}
            />
          </div>

          {backtestMutation.isError && <ErrorText error={backtestMutation.error} />}
          {calibrateMutation.isError && <ErrorText error={calibrateMutation.error} />}
          {sensitivityMutation.isError && <ErrorText error={sensitivityMutation.error} />}
          {reproducibilityMutation.isError && <ErrorText error={reproducibilityMutation.error} />}

          {backtestMutation.data && (
            <div className="mt-4 space-y-2">
              <p className="font-mono text-xs text-text-secondary">
                Holdout from {backtestMutation.data.holdout_start_year} · in-sample MAPE{" "}
                {formatMetric(backtestMutation.data.in_sample_metrics?.mape_percent as number | undefined)} ·
                holdout MAPE{" "}
                {formatMetric(backtestMutation.data.holdout_metrics?.mape_percent as number | undefined)} ·
                compared {String(backtestMutation.data.holdout_metrics?.observations_compared ?? "—")} test years
              </p>
              {backtestMutation.data.warnings.map((warning) => (
                <p key={warning} className="text-xs text-warning">{warning}</p>
              ))}
            </div>
          )}

          {calibrateMutation.data && (
            <div className="mt-4 space-y-2">
              <p className="font-mono text-xs text-text-secondary">
                Minted {calibrateMutation.data.new_version_number}: MAPE{" "}
                {formatMetric(calibrateMutation.data.mape_before_percent)}% →{" "}
                {formatMetric(calibrateMutation.data.mape_after_percent)}% (in-sample)
              </p>
              <ul className="font-mono text-xs text-text-secondary">
                {calibrateMutation.data.parameters.map((row) => (
                  <li key={row.parameter}>
                    {row.parameter}: {String(row.before)} → {String(row.after)}
                  </li>
                ))}
              </ul>
              {calibrateMutation.data.warnings.map((warning) => (
                <p key={warning} className="text-xs text-warning">{warning}</p>
              ))}
            </div>
          )}

          {sensitivityMutation.data && (
            <div className="mt-4">
              <p className="font-mono text-xs text-text-secondary">
                {sensitivityMutation.data.target_variable_code} at{" "}
                {sensitivityMutation.data.horizon_year}: base{" "}
                {formatMetric(sensitivityMutation.data.base_value_at_horizon ?? undefined)} — {sensitivityMutation.data.note}
              </p>
              <ul className="mt-1 font-mono text-xs text-text-secondary">
                {sensitivityMutation.data.rows.slice(0, 5).map((row, index) => (
                  <li key={`${row.parameter}-${row.factor}`}>
                    {index + 1}. {row.parameter} ×{row.factor}: {formatValue(row.delta_percent)}%
                  </li>
                ))}
              </ul>
            </div>
          )}

          {reproducibilityMutation.data && (
            <p className="mt-4 font-mono text-xs text-text-secondary">
              Deterministic:{" "}
              <span className={reproducibilityMutation.data.deterministic ? "text-world-green" : "text-critical"}>
                {String(reproducibilityMutation.data.deterministic)}
              </span>{" "}
              · variables {reproducibilityMutation.data.variables_compared.join(", ")} · hash{" "}
              {reproducibilityMutation.data.input_hash.slice(0, 12)}…
            </p>
          )}
        </section>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <ReportPanel
          title="Data quality"
          overall={dataQualityQuery.data?.overall_status}
          pending={dataQualityQuery.isPending}
          error={dataQualityQuery.error}
          onRefresh={() => dataQualityQuery.refetch()}
          checks={dataQualityQuery.data?.checks ?? []}
        />
        <ReportPanel
          title="Security posture"
          overall={securityQuery.data?.overall_status}
          pending={securityQuery.isPending}
          error={securityQuery.error}
          onRefresh={() => securityQuery.refetch()}
          checks={securityQuery.data?.checks ?? []}
          footer={securityQuery.data?.recommendation}
        />
      </div>

      <section className="rounded-md border border-border bg-panel p-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold">Performance (smoke timings)</h2>
          <button
            type="button"
            onClick={() => performanceQuery.refetch()}
            className="rounded bg-elevated px-2 py-1 text-xs text-text-primary"
          >
            Re-run
          </button>
        </div>
        {performanceQuery.isPending && <p className="mt-2 text-sm text-warning">Measuring…</p>}
        {performanceQuery.isError && <ErrorText error={performanceQuery.error} />}
        {performanceQuery.data && (
          <>
            <ul className="mt-2 divide-y divide-border font-mono text-xs text-text-secondary">
              {performanceQuery.data.operations.map((op) => (
                <li key={String(op.name)} className="flex justify-between py-1.5">
                  <span className="text-text-primary">{String(op.name)}</span>
                  <span>
                    {formatValue(Number(op.median_ms))} ms median ·{" "}
                    <span className={STATUS_TEXT[String(op.status)] ?? "text-text-secondary"}>
                      {String(op.status).toUpperCase()}
                    </span>{" "}
                    (target ≤{formatValue(Number(op.threshold_ms))} ms)
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-2 text-xs text-text-secondary">{performanceQuery.data.note}</p>
          </>
        )}
      </section>
    </div>
  );
}

function ActionButton({
  label,
  pending,
  onClick,
}: {
  label: string;
  pending: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      disabled={pending}
      onClick={onClick}
      className="rounded bg-elevated px-3 py-1.5 text-sm text-text-primary disabled:opacity-60"
    >
      {pending ? "Running…" : label}
    </button>
  );
}

function ErrorText({ error }: { error: Error }) {
  return <p className="mt-2 font-mono text-xs text-critical">{error.message}</p>;
}

function formatMetric(value: number | null | undefined): string {
  return value === undefined || value === null ? "—" : formatValue(value);
}

function ReportPanel({
  title,
  overall,
  pending,
  error,
  onRefresh,
  checks,
  footer,
}: {
  title: string;
  overall: string | undefined;
  pending: boolean;
  error: Error | null;
  onRefresh: () => void;
  checks: ReliabilityCheck[];
  footer?: string;
}) {
  return (
    <section className="rounded-md border border-border bg-panel p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold">
          {title}{" "}
          {overall && (
            <span className={`ml-2 font-mono text-xs ${STATUS_TEXT[overall] ?? ""}`}>
              {overall.toUpperCase()}
            </span>
          )}
        </h2>
        <button
          type="button"
          onClick={onRefresh}
          className="rounded bg-elevated px-2 py-1 text-xs text-text-primary"
        >
          Re-run
        </button>
      </div>
      {pending && <p className="mt-2 text-sm text-warning">Running checks…</p>}
      {error && <ErrorText error={error} />}
      <ul className="mt-2 space-y-1.5">
        {checks.map((check) => (
          <li key={check.name} className="text-xs">
            <span className={`font-mono font-semibold ${STATUS_TEXT[check.status] ?? ""}`}>
              {check.status.toUpperCase()}
            </span>{" "}
            <span className="font-mono text-text-primary">{check.name}</span>
            <span className="text-text-secondary"> — {check.summary}</span>
          </li>
        ))}
      </ul>
      {footer && <p className="mt-3 text-xs text-warning">{footer}</p>}
    </section>
  );
}
