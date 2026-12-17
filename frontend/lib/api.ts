/**
 * API client (WORLDOS.md §2.6: REST under /api/v1).
 * The frontend is never the source of truth for world data (§2.1) — all
 * world/simulation state is fetched from the backend through this base URL.
 */
export const API_BASE_URL: string =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function buildHealthUrl(baseUrl: string = API_BASE_URL): string {
  return `${baseUrl.replace(/\/+$/, "")}/api/v1/health`;
}

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL.replace(/\/+$/, "")}${path}`, {
    signal,
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Request failed: HTTP ${response.status} (${path})`);
  }
  return (await response.json()) as T;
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

// --- Ontology / registry types (backend §5.4-5.6) ------------------------

export interface WorldLayer {
  id: string;
  layer_code: string;
  layer_name: string;
  description: string | null;
  status: string;
}

export interface EntityType {
  id: string;
  layer_id: string;
  type_code: string;
  type_name: string;
  description: string | null;
}

export interface PhysicalVariable {
  id: string;
  variable_code: string;
  name: string;
  unit: string | null;
  data_type: string;
  layer_id: string | null;
}

export interface LayerDetail extends WorldLayer {
  entity_types: EntityType[];
  variables: PhysicalVariable[];
}

export interface WorldOverview {
  layers: number;
  entity_types: number;
  variables: number;
  geographic_regions: number;
  world_entities: number;
}

export type GeoJsonGeometry = {
  type: string;
  coordinates?: unknown;
};

export interface WorldEntity {
  id: string;
  entity_name: string;
  entity_type_id: string;
  entity_type_code: string | null;
  entity_type_name: string | null;
  layer_id: string | null;
  layer_code: string | null;
  layer_name: string | null;
  external_id: string | null;
  description: string | null;
  country_code: string | null;
  administrative_region: string | null;
  geometry: GeoJsonGeometry | null;
  latitude: number | null;
  longitude: number | null;
  operational_status: string;
  installation_date: string | null;
  last_observed_at: string | null;
  data_status: string;
  confidence_score: number | null;
  uncertainty_metadata: Record<string, unknown> | null;
  attributes: Record<string, unknown>;
}

export interface ObservationMetadata {
  measurement_method: string | null;
  spatial_resolution: string | null;
  temporal_resolution: string | null;
  processing_method: string | null;
}

export interface Observation {
  id: string;
  variable_id: string;
  entity_id: string | null;
  region_id: string | null;
  value: number;
  unit: string;
  observed_at: string;
  status: string;
  quality_flag: string;
  confidence_score: number | null;
  data_source: {
    id: string;
    provider_name: string;
    dataset_name: string;
    licence: string | null;
  } | null;
  metadata: ObservationMetadata | null;
}

export interface DataSource {
  id: string;
  provider_name: string;
  dataset_name: string;
  licence: string | null;
  format: string | null;
  geographic_coverage: string | null;
  temporal_coverage: string | null;
  last_ingested_at: string | null;
}

// --- Queries --------------------------------------------------------------

export const getOverview = (signal?: AbortSignal) =>
  getJson<WorldOverview>("/api/v1/world/overview", signal);

export const getLayers = (signal?: AbortSignal) =>
  getJson<WorldLayer[]>("/api/v1/world/layers", signal);

export const getVariables = (signal?: AbortSignal) =>
  getJson<PhysicalVariable[]>("/api/v1/variables", signal);

export const getLayerDetail = (layerId: string, signal?: AbortSignal) =>
  getJson<LayerDetail>(`/api/v1/world/layers/${layerId}`, signal);

export interface EntityListParams {
  q?: string;
  countryCode?: string;
  entityTypeId?: string;
  dataStatus?: string;
  bbox?: string;
  limit?: number;
  offset?: number;
}

export function buildEntitiesQuery(params: EntityListParams): string {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.countryCode) search.set("country_code", params.countryCode);
  if (params.entityTypeId) search.set("entity_type_id", params.entityTypeId);
  if (params.dataStatus) search.set("data_status", params.dataStatus);
  if (params.bbox) search.set("bbox", params.bbox);
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  const query = search.toString();
  return query ? `?${query}` : "";
}

export const listEntities = (params: EntityListParams = {}, signal?: AbortSignal) =>
  getJson<WorldEntity[]>(`/api/v1/entities${buildEntitiesQuery(params)}`, signal);

export const getEntity = (entityId: string, signal?: AbortSignal) =>
  getJson<WorldEntity>(`/api/v1/entities/${entityId}`, signal);

export const listEntityObservations = (entityId: string, signal?: AbortSignal) =>
  getJson<Observation[]>(
    `/api/v1/observations?entity_id=${encodeURIComponent(entityId)}&limit=10`,
    signal,
  );

export const listDataSources = (signal?: AbortSignal) =>
  getJson<DataSource[]>("/api/v1/data-sources", signal);

// --- Analytics / World Intelligence (Phase 4) ------------------------------

export interface GeographicRegion {
  id: string;
  region_code: string;
  region_name: string;
  region_type: string;
  country_code: string | null;
  parent_region_id: string | null;
  geometry?: GeoJsonGeometry | null;
}

export interface Indicator {
  variable_id: string;
  variable_code: string;
  name: string;
  unit: string;
  value: number;
  status: string;
  observed_at: string;
  region_id: string | null;
  data_source: {
    id: string;
    provider_name: string;
    dataset_name: string;
    licence: string | null;
  } | null;
}

export interface SeriesPoint {
  observed_at: string;
  value: number;
  unit: string;
  status: string;
}

export interface IndicatorSeries {
  variable_id: string;
  variable_code: string;
  name: string;
  unit: string | null;
  points: SeriesPoint[];
}

export const listRegions = (signal?: AbortSignal) =>
  getJson<GeographicRegion[]>("/api/v1/world/regions", signal);

export const getRegionalIndicators = (regionId: string, signal?: AbortSignal) =>
  getJson<Indicator[]>(`/api/v1/analytics/regions/${regionId}`, signal);

// --- Model registry / validation (Phase 5) ---------------------------------

export interface SimulationModelInfo {
  id: string;
  model_code: string;
  model_name: string;
  model_category: string;
  description: string | null;
  domain: string | null;
  status: string;
}

export interface ModelVersionInfo {
  id: string;
  version_number: string;
  formulation: string | null;
  assumptions: string[] | null;
  known_limitations: string | null;
  supported_resolution: string | null;
  validation_metrics: Record<string, unknown> | null;
  parameters: {
    parameter_name: string;
    default_value: unknown;
    unit: string | null;
    description: string | null;
  }[];
}

export interface ValidationComparison {
  year: number;
  observed: number;
  modeled: number;
  error_percent: number;
}

export interface ValidationReport {
  model_code: string;
  version_number: string;
  region_code: string;
  status: string;
  run_id: string;
  metrics: {
    observations_compared?: number;
    mape_percent?: number;
    mae?: number;
    rmse?: number;
    bias_percent?: number;
    comparator_variable_code?: string;
  } | null;
  comparisons: ValidationComparison[];
  assumptions: string[];
  warnings: string[];
}

export const getModels = (signal?: AbortSignal) =>
  getJson<SimulationModelInfo[]>("/api/v1/models", signal);

export const getModelVersions = (modelId: string, signal?: AbortSignal) =>
  getJson<ModelVersionInfo[]>(`/api/v1/models/${modelId}/versions`, signal);

export async function validateModel(
  modelId: string,
  regionCode: string,
): Promise<ValidationReport> {
  const response = await fetch(
    `${API_BASE_URL.replace(/\/+$/, "")}/api/v1/models/${modelId}/validate`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ region_code: regionCode }),
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error(`Validation failed: HTTP ${response.status}`);
  }
  return (await response.json()) as ValidationReport;
}

// --- Dependency graph / impact (Phase 6) -----------------------------------

export interface DependencyGraphNode {
  id: string;
  variable_code: string;
  name: string;
  unit: string | null;
}

export interface DependencyGraphEdge {
  id: string;
  source_code: string | null;
  target_code: string | null;
  relationship_type: string;
  influence_direction: string;
  elasticity: number;
  time_delay_years: number;
  confidence_level: number | null;
  validation_status: string;
}

export interface DependencyGraph {
  nodes: DependencyGraphNode[];
  edges: DependencyGraphEdge[];
}

export interface DependencyImpact {
  variable_code: string;
  name: string;
  effect_percent: number;
  arrival_offset_years: number;
  hops: number;
  path: string[];
}

export interface DependencyImpactReport {
  variable_code: string;
  change_percent: number;
  region_code: string | null;
  impacts: DependencyImpact[];
  cycles_detected: string[][];
  assumptions: string[];
  warnings: string[];
}

export const getDependencyGraph = (signal?: AbortSignal) =>
  getJson<DependencyGraph>("/api/v1/dependencies/graph", signal);

export async function estimateDependencyImpact(
  variableCode: string,
  changePercent: number,
  regionCode: string,
): Promise<DependencyImpactReport> {
  const response = await fetch(
    `${API_BASE_URL.replace(/\/+$/, "")}/api/v1/analytics/dependency-impact`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        variable_code: variableCode,
        change_percent: changePercent,
        region_code: regionCode,
      }),
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error(`Impact estimate failed: HTTP ${response.status}`);
  }
  return (await response.json()) as DependencyImpactReport;
}

// --- Scenarios / Alternative Reality Engine (Phase 7) ----------------------

export interface Scenario {
  id: string;
  scenario_name: string;
  description: string | null;
  geographic_scope: string | null;
  simulation_duration: number | null;
  simulation_status: string;
  created_at: string;
}

export interface ScenarioIntervention {
  id: string;
  target_variable_id: string;
  target_variable_code: string | null;
  intervention_type: string;
  modified_value: number | null;
  change_percentage: number | null;
  effective_start: string | null;
  original_value: number | null;
}

export interface ScenarioStatus {
  scenario_id: string;
  scenario_status: string;
  latest_run: {
    run_id: string;
    status: string;
    checkpoint_reference: string | null;
    reproducibility_hash: string | null;
    error_message: string | null;
  } | null;
}

export interface ScenarioResult {
  id: string;
  variable_id: string;
  simulated_value: number;
  unit: string;
  quality_status: string;
  uncertainty_metadata: { year?: number } | null;
}

export interface ScenarioCompareVariable {
  variable_code: string;
  unit: string | null;
  years: {
    year: number;
    baseline: number | null;
    simulated: number | null;
    percent_diff: number | null;
  }[];
}

export interface ScenarioCompare {
  variables: ScenarioCompareVariable[];
  assumptions: string[];
  warnings: string[];
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL.replace(/\/+$/, "")}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Request failed: HTTP ${response.status} (${path})`);
  }
  return (await response.json()) as T;
}

export const listScenarios = (signal?: AbortSignal) =>
  getJson<Scenario[]>("/api/v1/scenarios", signal);

export const createScenario = (payload: {
  scenario_name: string;
  geographic_scope: string;
  simulation_duration_years: number;
}) => postJson<Scenario>("/api/v1/scenarios", payload);

export const listInterventions = (scenarioId: string, signal?: AbortSignal) =>
  getJson<ScenarioIntervention[]>(`/api/v1/scenarios/${scenarioId}/interventions`, signal);

export const addIntervention = (
  scenarioId: string,
  payload: {
    target_variable_id: string;
    intervention_type: "percent_change" | "set_value";
    change_percentage?: number;
    modified_value?: number;
    effective_start?: string;
  },
) => postJson<ScenarioIntervention>(`/api/v1/scenarios/${scenarioId}/interventions`, payload);

export const runScenario = (scenarioId: string) =>
  postJson<{ scenario_id: string; run_id: string; status: string }>(
    `/api/v1/scenarios/${scenarioId}/run`,
    {},
  );

export const getScenarioStatus = (scenarioId: string, signal?: AbortSignal) =>
  getJson<ScenarioStatus>(`/api/v1/scenarios/${scenarioId}/status`, signal);

export const getScenarioResults = (scenarioId: string, signal?: AbortSignal) =>
  getJson<ScenarioResult[]>(`/api/v1/scenarios/${scenarioId}/results`, signal);

export const getScenarioCompare = (scenarioId: string, signal?: AbortSignal) =>
  getJson<ScenarioCompare>(`/api/v1/scenarios/${scenarioId}/compare`, signal);

// --- Phase 8: timeline / geo / explanation / uncertainty / export ----------

export interface TimelineEvent {
  year: number;
  kind: string;
  variable_code: string | null;
  description: string;
}

export interface TimelineResponse {
  events: TimelineEvent[];
  variables: {
    variable_code: string;
    first_deviation_year: number | null;
    peak_year: number | null;
    peak_percent_diff: number | null;
  }[];
}

export interface GeoImpact {
  region_code: string;
  region_name: string;
  note: string;
  impacted_variables: {
    variable_code: string;
    name: string;
    peak_percent_diff: number | null;
    peak_year: number | null;
    first_deviation_year: number | null;
  }[];
  regions: {
    region_code: string;
    region_name: string;
    region_type: string;
    is_scenario_region: boolean;
  }[];
}

export interface Explanation {
  summary: string;
  chains: {
    path: string[];
    effect_percent: number;
    arrival_offset_years: number;
    explanation: string;
  }[];
  assumptions: string[];
  warnings: string[];
}

export interface UncertaintyBandPoint {
  year: number;
  minimum: number;
  median: number;
  maximum: number;
}

export interface UncertaintyReport {
  band: UncertaintyBandPoint[];
  runs: { label: string; value_at_horizon: number | null }[];
  assumptions: string[];
  note: string;
}

export const getScenarioTimeline = (scenarioId: string, signal?: AbortSignal) =>
  getJson<TimelineResponse>(`/api/v1/scenarios/${scenarioId}/timeline`, signal);

export const getScenarioGeoImpact = (scenarioId: string, signal?: AbortSignal) =>
  getJson<GeoImpact>(`/api/v1/scenarios/${scenarioId}/geo-impact`, signal);

export const getScenarioExplanation = (
  scenarioId: string,
  variableCode: string,
  signal?: AbortSignal,
) =>
  getJson<Explanation>(
    `/api/v1/scenarios/${scenarioId}/explanation?variable_code=${encodeURIComponent(variableCode)}`,
    signal,
  );

export const getScenarioUncertainty = (scenarioId: string, variableCode: string) =>
  postJson<UncertaintyReport>(`/api/v1/scenarios/${scenarioId}/uncertainty`, {
    variable_code: variableCode,
  });

/** Download a scenario export (json/csv) or markdown report as a file. */
export async function downloadScenarioExport(
  scenarioId: string,
  kind: "json" | "csv" | "report",
): Promise<void> {
  const path =
    kind === "report"
      ? `/api/v1/scenarios/${scenarioId}/report`
      : `/api/v1/scenarios/${scenarioId}/export?format=${kind}`;
  const response = await fetch(`${API_BASE_URL.replace(/\/+$/, "")}${path}`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Export failed: HTTP ${response.status}`);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `scenario-${scenarioId}.${kind === "report" ? "md" : kind}`;
  link.click();
  URL.revokeObjectURL(url);
}

// --- Phase 9: validation & reliability -------------------------------------

export interface BacktestReport {
  model_code: string;
  version_number: string;
  holdout_start_year: number;
  in_sample_metrics: Record<string, unknown> | null;
  holdout_metrics: Record<string, unknown> | null;
  comparisons: {
    year: number;
    observed: number;
    modeled: number;
    error_percent: number;
  }[];
  warnings: string[];
}

export interface CalibrationReport {
  model_code: string;
  new_version_number: string;
  mape_before_percent: number | null;
  mape_after_percent: number | null;
  parameters: { parameter: string; before: unknown; after: unknown }[];
  warnings: string[];
}

export interface SensitivityReport {
  model_code: string;
  target_variable_code: string | null;
  horizon_year: number | null;
  base_value_at_horizon: number | null;
  rows: {
    parameter: string;
    factor: number;
    output_value: number;
    delta_percent: number;
  }[];
  note: string;
}

export interface ReliabilityCheck {
  name: string;
  status: string;
  summary: string;
  count: number | null;
}

export const runBacktest = (modelId: string, holdoutStartYear: number) =>
  postJson<BacktestReport>(`/api/v1/models/${modelId}/backtest`, {
    region_code: "IN",
    holdout_start_year: holdoutStartYear,
  });

export const calibrateModel = (modelId: string) =>
  postJson<CalibrationReport>(`/api/v1/models/${modelId}/calibrate`, {
    region_code: "IN",
  });

export const getSensitivity = (modelId: string) =>
  postJson<SensitivityReport>(`/api/v1/models/${modelId}/sensitivity`, {
    region_code: "IN",
  });

export const getReproducibility = (modelId: string) =>
  postJson<{
    deterministic: boolean;
    variables_compared: string[];
    input_hash: string;
  }>(`/api/v1/models/${modelId}/reproducibility`, { region_code: "IN" });

export const getDataQualityReport = (signal?: AbortSignal) =>
  getJson<{ overall_status: string; checks: ReliabilityCheck[] }>(
    "/api/v1/validation/data-quality",
    signal,
  );

export const getPerformanceReport = (signal?: AbortSignal) =>
  getJson<{ operations: Record<string, unknown>[]; note: string }>(
    "/api/v1/validation/performance",
    signal,
  );

export const getSecurityReport = (signal?: AbortSignal) =>
  getJson<{ overall_status: string; checks: ReliabilityCheck[]; recommendation: string }>(
    "/api/v1/validation/security",
    signal,
  );

export const getIndicatorSeries = (
  regionId: string,
  variableId: string,
  signal?: AbortSignal,
) =>
  getJson<IndicatorSeries>(
    `/api/v1/analytics/regions/${regionId}/variables/${variableId}/series`,
    signal,
  );

/** Lon/lat pair for map rendering: GeoJSON Point coordinates win, else lat/lon fields. */
export function entityCoordinates(entity: WorldEntity): [number, number] | null {
  const geometry = entity.geometry;
  if (
    geometry?.type === "Point" &&
    Array.isArray(geometry.coordinates) &&
    geometry.coordinates.length >= 2 &&
    typeof geometry.coordinates[0] === "number" &&
    typeof geometry.coordinates[1] === "number"
  ) {
    return [geometry.coordinates[0], geometry.coordinates[1]];
  }
  if (entity.longitude !== null && entity.latitude !== null) {
    return [entity.longitude, entity.latitude];
  }
  return null;
}
