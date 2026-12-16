import { describe, expect, it } from "vitest";

import { buildHealthUrl } from "./api";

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
