"use client";

import { useQuery } from "@tanstack/react-query";

import { API_BASE_URL, getHealth } from "@/lib/api";

/**
 * Live backend connectivity check (TASK 01 deliverable).
 * States are explicit (§3.6): loading / unreachable / connected — the UI never
 * silently substitutes fabricated status for a real check.
 */
export function BackendStatus() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => getHealth(signal),
    refetchInterval: 15_000,
    retry: false,
  });

  return (
    <section aria-label="Backend status" className="rounded-md border border-border bg-panel p-4">
      <h2 className="text-sm font-semibold tracking-wide text-text-primary">Backend status</h2>
      <p className="mt-1 font-mono text-xs text-text-secondary">{API_BASE_URL}/api/v1/health</p>

      {health.isPending && <p className="mt-3 text-sm text-warning">Checking backend…</p>}

      {health.isError && (
        <div className="mt-3 text-sm">
          <p className="font-medium text-critical">Backend unreachable</p>
          <p className="mt-1 text-text-secondary">
            Start the API (`uvicorn app.main:app --port 8000` in `backend/`, or
            `docker compose up backend`) and this panel will reconnect automatically.
          </p>
          <p className="mt-2 font-mono text-xs text-warning">{health.error.message}</p>
        </div>
      )}

      {health.isSuccess && (
        <dl className="mt-3 space-y-1 font-mono text-xs text-text-secondary">
          <div className="flex justify-between">
            <dt>Status</dt>
            <dd className="text-world-green">{health.data.status}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Service</dt>
            <dd className="text-text-primary">{health.data.service}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Version</dt>
            <dd className="text-text-primary">{health.data.version}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Environment</dt>
            <dd className="text-text-primary">{health.data.environment}</dd>
          </div>
        </dl>
      )}
    </section>
  );
}
