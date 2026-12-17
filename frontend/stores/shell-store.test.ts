import { beforeEach, describe, expect, it } from "vitest";

import { useShellStore } from "./shell-store";

describe("shell store", () => {
  beforeEach(() => {
    useShellStore.setState({
      activeSection: "World Home",
      selectedLayerId: null,
      selectedEntityId: null,
      selectedRegionCode: "IN",
      currentScenarioId: null,
    });
  });

  it("inspectEntity selects the entity and opens Explore Earth", () => {
    useShellStore.getState().inspectEntity("entity-123");

    const state = useShellStore.getState();
    expect(state.selectedEntityId).toBe("entity-123");
    expect(state.activeSection).toBe("Explore Earth");
  });

  it("tracks layer and region selections independently", () => {
    useShellStore.getState().setSelectedLayerId("layer-09");

    expect(useShellStore.getState().selectedLayerId).toBe("layer-09");
    expect(useShellStore.getState().activeSection).toBe("World Home");
    expect(useShellStore.getState().selectedRegionCode).toBe("IN");
  });
});
