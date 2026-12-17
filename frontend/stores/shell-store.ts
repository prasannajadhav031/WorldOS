import { create } from "zustand";

/**
 * Primary navigation (redesign naming — plain language for first-time users).
 * Internal section keys stay stable where screens existed before; only the
 * user-facing labels changed during the frontend redesign.
 */
export const NAV_SECTIONS = [
  "World Home",
  "Explore Earth",
  "Understand the World",
  "World Systems",
  "Simulation Studio",
  "World Timeline",
  "Research & Reliability",
  "Data Sources",
  "Settings",
] as const;

export type NavSection = (typeof NAV_SECTIONS)[number];

/** Short descriptions shown in the expanded sidebar. */
export const NAV_DESCRIPTIONS: Record<NavSection, string> = {
  "World Home": "The planet at a glance",
  "Explore Earth": "Interactive globe & places",
  "Understand the World": "Countries, indicators, sources",
  "World Systems": "How Earth's systems connect",
  "Simulation Studio": "What-if experiments & models",
  "World Timeline": "When impacts happen",
  "Research & Reliability": "Validation & data quality",
  "Data Sources": "Where every number comes from",
  Settings: "Workspace preferences",
};

interface ShellState {
  activeSection: NavSection;
  selectedLayerId: string | null;
  selectedEntityId: string | null;
  selectedRegionCode: string;
  currentScenarioId: string | null;
  setActiveSection: (section: NavSection) => void;
  setSelectedLayerId: (layerId: string | null) => void;
  setSelectedEntityId: (entityId: string | null) => void;
  setSelectedRegionCode: (regionCode: string) => void;
  setCurrentScenarioId: (scenarioId: string | null) => void;
  /** Select an entity and jump to the Explore Earth inspector context. */
  inspectEntity: (entityId: string) => void;
}

export const useShellStore = create<ShellState>((set) => ({
  activeSection: "World Home",
  selectedLayerId: null,
  selectedEntityId: null,
  selectedRegionCode: "IN",
  currentScenarioId: null,
  setActiveSection: (section) => set({ activeSection: section }),
  setSelectedLayerId: (layerId) => set({ selectedLayerId: layerId }),
  setSelectedEntityId: (entityId) => set({ selectedEntityId: entityId }),
  setSelectedRegionCode: (regionCode) => set({ selectedRegionCode: regionCode }),
  setCurrentScenarioId: (scenarioId) => set({ currentScenarioId: scenarioId }),
  inspectEntity: (entityId) =>
    set({ selectedEntityId: entityId, activeSection: "Explore Earth" }),
}));
