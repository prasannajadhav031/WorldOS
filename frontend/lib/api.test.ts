import { describe, expect, it } from "vitest";

import { buildEntitiesQuery, buildHealthUrl, entityCoordinates } from "./api";
import type { WorldEntity } from "./api";

describe("buildHealthUrl", () => {
  it("targets the versioned health endpoint", () => {
    expect(buildHealthUrl("http://localhost:8000")).toBe(
      "http://localhost:8000/api/v1/health",
    );
  });

  it("trims trailing slashes from the base URL", () => {
    expect(buildHealthUrl("http://localhost:8000///")).toBe(
      "http://localhost:8000/api/v1/health",
    );
  });
});

describe("buildEntitiesQuery", () => {
  it("serializes filters and pagination", () => {
    expect(
      buildEntitiesQuery({ q: "hydro plant", countryCode: "IN", limit: 5 }),
    ).toBe("?q=hydro+plant&country_code=IN&limit=5");
  });

  it("returns empty string without params", () => {
    expect(buildEntitiesQuery({})).toBe("");
  });
});

describe("entityCoordinates", () => {
  const base = {
    id: "1",
    entity_name: "Test",
    entity_type_id: "t",
    entity_type_code: null,
    entity_type_name: null,
    layer_id: null,
    layer_code: null,
    layer_name: null,
    external_id: null,
    description: null,
    country_code: null,
    administrative_region: null,
    geometry: null,
    latitude: 28.6,
    longitude: 77.2,
    operational_status: "unknown",
    installation_date: null,
    last_observed_at: null,
    data_status: "UNKNOWN",
    confidence_score: null,
    uncertainty_metadata: null,
    attributes: {},
  } satisfies WorldEntity;

  it("falls back to latitude/longitude fields", () => {
    expect(entityCoordinates(base)).toEqual([77.2, 28.6]);
  });

  it("prefers GeoJSON Point coordinates", () => {
    expect(
      entityCoordinates({
        ...base,
        geometry: { type: "Point", coordinates: [10, 20] },
      }),
    ).toEqual([10, 20]);
  });

  it("returns null when no location is recorded", () => {
    expect(
      entityCoordinates({ ...base, latitude: null, longitude: null }),
    ).toBeNull();
  });
});
