"use client";

import { useQuery } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { BackendStatus } from "@/components/backend-status";
import { Dashboard } from "@/components/dashboard";
import { DataSourcesPanel } from "@/components/data-sources-panel";
import { EntityInspector } from "@/components/entity-inspector";
import { GlobalSearch } from "@/components/global-search";
import { SystemsBrowser } from "@/features/entity-registry/SystemsBrowser";
import { ResearchCenter } from "@/features/research/ResearchCenter";
import { SimulationLab } from "@/features/simulation-lab/SimulationLab";
import { TimelineView } from "@/features/timeline/TimelineView";
import { WorldExplorer } from "@/features/world-explorer/WorldExplorer";
import { WorldIntelligence } from "@/features/world-intelligence/WorldIntelligence";
import { listScenarios } from "@/lib/api";
import {
  NAV_DESCRIPTIONS,
  NAV_SECTIONS,
  useShellStore,
  type NavSection,
} from "@/stores/shell-store";

/**
 * App shell (redesign): globe-first workspace with a glass top bar
 * (brand · global search · current-world selector · settings), a collapsible
 * icon sidebar on desktop / scrollable top strip on mobile, and a contextual
 * right inspector. Sections without a delivered screen (Settings) say so
 * honestly instead of pretending to work (§12).
 */
const PLACEHOLDER_PHASE: Partial<Record<NavSection, string>> = {
  Settings:
    "Workspace preferences (profile, display, access) arrive with user accounts. Everything else in WORLDOS is fully functional today.",
};

const NAV_ICON_PATHS: Record<NavSection, ReactNode> = {
  "World Home": (
    <path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />
  ),
  "Explore Earth": (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c2.5 2.6 3.9 5.7 3.9 9s-1.4 6.4-3.9 9c-2.5-2.6-3.9-5.7-3.9-9S9.5 5.6 12 3z" />
    </>
  ),
  "Understand the World": (
    <>
      <path d="M5 20v-6M11 20V6M17 20v-9" />
      <path d="M3 20h18" />
    </>
  ),
  "World Systems": (
    <>
      <circle cx="6" cy="6" r="2.5" />
      <circle cx="18" cy="8" r="2.5" />
      <circle cx="9" cy="18" r="2.5" />
      <path d="M8.2 7.2 15.6 7.8M7.2 8.3l1.2 7M16.3 10.2l-5.2 5.7" />
    </>
  ),
  "Simulation Studio": (
    <>
      <path d="M9 3h6M10 3v5.5L4.6 18a2 2 0 0 0 1.8 3h11.2a2 2 0 0 0 1.8-3L14 8.5V3" />
      <path d="M7.5 14h9" />
    </>
  ),
  "World Timeline": (
    <>
      <path d="M3 12a9 9 0 1 0 2.6-6.4M3 4v5h5" />
      <path d="M12 7v5l3 3" />
    </>
  ),
  "Research & Reliability": (
    <>
      <path d="M12 3l7 3v6c0 4.5-3 7.6-7 9-4-1.4-7-4.5-7-9V6z" />
      <path d="m9 12 2 2 4-4" />
    </>
  ),
  "Data Sources": (
    <>
      <ellipse cx="12" cy="5.5" rx="7" ry="2.8" />
      <path d="M5 5.5v13c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8v-13" />
      <path d="M5 12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8" />
    </>
  ),
  Settings: (
    <>
      <path d="M4 7h9M19 7h1M4 17h3M13 17h7" />
      <circle cx="16" cy="7" r="2.2" />
      <circle cx="10" cy="17" r="2.2" />
    </>
  ),
};

function NavIcon({ section }: { section: NavSection }) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5 shrink-0"
    >
      {NAV_ICON_PATHS[section]}
    </svg>
  );
}

function WorldSelector() {
  const currentScenarioId = useShellStore((state) => state.currentScenarioId);
  const setCurrentScenarioId = useShellStore((state) => state.setCurrentScenarioId);
  const setActiveSection = useShellStore((state) => state.setActiveSection);

  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: ({ signal }) => listScenarios(signal),
    retry: false,
  });
  const completed = (scenariosQuery.data ?? []).filter(
    (scenario) => scenario.simulation_status === "completed",
  );

  return (
    <div className="hidden shrink-0 items-center gap-2 md:flex">
      <label htmlFor="world-selector" className="sr-only">
        Current world
      </label>
      <select
        id="world-selector"
        value={currentScenarioId ?? "baseline"}
        onChange={(event) => {
          const value = event.target.value;
          if (value === "baseline") {
            setCurrentScenarioId(null);
          } else {
            setCurrentScenarioId(value);
            setActiveSection("Simulation Studio");
          }
        }}
        className="glass max-w-44 rounded-full px-3 py-1.5 text-xs text-text-primary focus:border-scientific-blue focus:outline-none"
        title="Current world: baseline reality, or a completed alternative-world scenario (opens in Simulation Studio)"
      >
        <option value="baseline">◉ Baseline world</option>
        {completed.map((scenario) => (
          <option key={scenario.id} value={scenario.id}>
            ◉ {scenario.scenario_name}
          </option>
        ))}
      </select>
    </div>
  );
}

export function AppShell() {
  const activeSection = useShellStore((state) => state.activeSection);
  const setActiveSection = useShellStore((state) => state.setActiveSection);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="flex h-screen flex-col bg-deep-space text-text-primary">
      <header className="glass z-20 flex items-center gap-3 border-x-0 border-t-0 px-3 py-2.5 sm:px-4">
        <div className="flex shrink-0 items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-full border border-cyan-accent/40 bg-panel text-cyan-accent">
            <NavIcon section="Explore Earth" />
          </span>
          <span className="leading-tight">
            <span className="block text-sm font-semibold tracking-[0.22em]">WORLDOS</span>
            <span className="hidden text-[10px] tracking-wide text-text-secondary lg:block">
              A living digital twin of Earth
            </span>
          </span>
        </div>

        <div className="flex flex-1 justify-center px-2">
          <GlobalSearch />
        </div>

        <WorldSelector />

        <button
          type="button"
          onClick={() => setActiveSection("Settings")}
          aria-label="Settings"
          title="Settings"
          className="shrink-0 rounded-full p-2 text-text-secondary transition-colors hover:bg-panel hover:text-text-primary"
        >
          <NavIcon section="Settings" />
        </button>
      </header>

      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <nav
          aria-label="Primary"
          className={`order-2 shrink-0 border-border bg-midnight lg:order-1 lg:border-r ${
            collapsed ? "lg:w-[68px]" : "lg:w-60"
          } flex flex-row gap-1 overflow-x-auto border-t p-2 transition-[width] duration-300 lg:flex-col lg:overflow-x-visible lg:overflow-y-auto lg:p-3`}
        >
          <ul className="flex flex-row gap-1 lg:flex-col lg:space-y-1">
            {NAV_SECTIONS.map((section) => {
              const active = section === activeSection;
              return (
                <li key={section} className="shrink-0">
                  <button
                    type="button"
                    onClick={() => setActiveSection(section)}
                    aria-current={active ? "page" : undefined}
                    title={collapsed ? section : undefined}
                    className={`flex items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors ${
                      active
                        ? "bg-elevated text-text-primary shadow-[inset_0_0_0_1px_rgba(84,200,255,0.25)]"
                        : "text-text-secondary hover:bg-panel hover:text-text-primary"
                    }`}
                  >
                    <NavIcon section={section} />
                    <span className={collapsed ? "hidden lg:sr-only" : ""}>
                      <span className="block whitespace-nowrap text-sm">{section}</span>
                      {!collapsed && (
                        <span className="hidden text-[11px] text-text-secondary lg:block">
                          {NAV_DESCRIPTIONS[section]}
                        </span>
                      )}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          <button
            type="button"
            onClick={() => setCollapsed((value) => !value)}
            aria-expanded={!collapsed}
            className="mt-auto hidden shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs text-text-secondary transition-colors hover:bg-panel hover:text-text-primary lg:flex"
          >
            <span aria-hidden>{collapsed ? "»" : "«"}</span>
            {!collapsed && <span>Collapse</span>}
          </button>
        </nav>

        <main className="order-1 flex min-h-0 min-w-0 flex-1 flex-col p-3 sm:p-5 lg:order-2">
          <div key={activeSection} className="page-enter flex min-h-0 flex-1 flex-col">
            {activeSection === "World Home" && <Dashboard />}
            {activeSection === "Explore Earth" && <WorldExplorer />}
            {activeSection === "Understand the World" && <WorldIntelligence />}
            {activeSection === "World Systems" && <SystemsBrowser />}
            {activeSection === "Simulation Studio" && <SimulationLab />}
            {activeSection === "World Timeline" && <TimelineView />}
            {activeSection === "Research & Reliability" && <ResearchCenter />}
            {activeSection === "Data Sources" && <DataSourcesPanel />}
            {PLACEHOLDER_PHASE[activeSection] && (
              <div className="overflow-y-auto">
                <h1 className="text-xl font-semibold">{activeSection}</h1>
                <p className="mt-2 max-w-prose text-sm text-text-secondary">
                  {PLACEHOLDER_PHASE[activeSection]}
                </p>
              </div>
            )}
          </div>
        </main>

        <aside className="order-3 max-h-[38vh] shrink-0 space-y-3 overflow-y-auto border-t border-border bg-midnight p-3 sm:p-4 lg:max-h-none lg:w-80 lg:border-l lg:border-t-0">
          <EntityInspector />
          <BackendStatus />
          <section className="glass rounded-xl p-4">
            <h2 className="text-sm font-semibold tracking-wide">About the labels</h2>
            <p className="mt-2 text-sm leading-relaxed text-text-secondary">
              Every number shows where it came from: <span className="text-world-green">OBSERVED</span> (measured),{" "}
              <span className="text-warning">ESTIMATED</span> (compiled estimate),{" "}
              <span className="text-cyan-accent">SIMULATED</span> (model output), or{" "}
              <span className="text-text-secondary">UNKNOWN</span> (not yet sourced).
              Simulated results are never presented as observations.
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
}
