/**
 * API client configuration (WORLDOS.md §2.6: REST under /api/v1).
 * The frontend is never the source of truth for world data (§2.1) — all
 * world/simulation state is fetched from the backend through this base URL.
 */
export const API_BASE_URL: string =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function buildHealthUrl(baseUrl: string = API_BASE_URL): string {
  return `${baseUrl.replace(/\/+$/, "")}/api/v1/health`;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
}

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetch(buildHealthUrl(), { signal, cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Health check failed: HTTP ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}
