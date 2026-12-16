import { beforeEach, describe, expect, it } from "vitest";

import { useShellStore } from "./shell-store";

describe("shell store", () => {
  beforeEach(() => {
    useShellStore.setState({
      activeSection: "Overview",
      selectedLayerId: null,
      selectedEntityId: null,
    });
  });

  it("inspectEntity selects the entity and opens World Explorer", () => {
    useShellStore.getState().inspectEntity("entity-123");

    const state = useShellStore.getState();
    expect(state.selectedEntityId).toBe("entity-123");
    expect(state.activeSection).toBe("World Explorer");
  });

  it("tracks the selected world layer independently", () => {
    useShellStore.getState().setSelectedLayerId("layer-09");

    expect(useShellStore.getState().selectedLayerId).toBe("layer-09");
    expect(useShellStore.getState().activeSection).toBe("Overview");
  });
});
