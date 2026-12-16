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
  setActiveSection: (section: NavSection) => void;
}

export const useShellStore = create<ShellState>((set) => ({
  activeSection: "Overview",
  setActiveSection: (section) => set({ activeSection: section }),
}));
