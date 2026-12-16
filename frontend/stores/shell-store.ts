import { create } from "zustand";

/** Primary navigation sections (WORLDOS.md §3.2). */
export const NAV_SECTIONS = [
  "Overview",
  "World Explorer",
  "World Intelligence",
  "Systems",
  "Simulation Lab",
  "Scenarios",
  "Timeline",
  "Research",
  "Data Sources",
  "Settings",
] as const;

export type NavSection = (typeof NAV_SECTIONS)[number];

interface ShellState {
  activeSection: NavSection;
  selectedLayerId: string | null;
  selectedEntityId: string | null;
  setActiveSection: (section: NavSection) => void;
  setSelectedLayerId: (layerId: string | null) => void;
  setSelectedEntityId: (entityId: string | null) => void;
  /** Select an entity and jump to the World Explorer inspector context. */
  inspectEntity: (entityId: string) => void;
}

export const useShellStore = create<ShellState>((set) => ({
  activeSection: "Overview",
  selectedLayerId: null,
  selectedEntityId: null,
  setActiveSection: (section) => set({ activeSection: section }),
  setSelectedLayerId: (layerId) => set({ selectedLayerId: layerId }),
  setSelectedEntityId: (entityId) => set({ selectedEntityId: entityId }),
  inspectEntity: (entityId) =>
    set({ selectedEntityId: entityId, activeSection: "World Explorer" }),
}));
