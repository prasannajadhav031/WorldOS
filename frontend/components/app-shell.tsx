"use client";

import { BackendStatus } from "@/components/backend-status";
import { Dashboard } from "@/components/dashboard";
import { DataSourcesPanel } from "@/components/data-sources-panel";
import { EntityInspector } from "@/components/entity-inspector";
import { GlobalSearch } from "@/components/global-search";
import { SystemsBrowser } from "@/features/entity-registry/SystemsBrowser";
import { SimulationLab } from "@/features/simulation-lab/SimulationLab";
import { ResearchCenter } from "@/features/research/ResearchCenter";
import { TimelineView } from "@/features/timeline/TimelineView";
import { WorldIntelligence } from "@/features/world-intelligence/WorldIntelligence";
import { WorldExplorer } from "@/features/world-explorer/WorldExplorer";
import { NAV_SECTIONS, useShellStore, type NavSection } from "@/stores/shell-store";

/**
 * App shell (WORLDOS.md §4.5): top bar (branding + global search), left
 * sidebar navigation (§3.2), center workspace, right inspector (§3.4
 * Screen 08). Sections whose phase has not arrived say so honestly instead
 * of presenting fake functionality (§4.12).
 */
const PLACEHOLDER_PHASE: Partial<Record<NavSection, string>> = {
  Scenarios: "Phase 7 — scenario creation, interventions, and async runs (§2.6).",
  Settings: "Later phase — profile, workspaces, and access permissions (§3.4 Screen 15).",
};

export function AppShell() {
  const activeSection = useShellStore((state) => state.activeSection);
  const setActiveSection = useShellStore((state) => state.setActiveSection);

  return (
    <div className="flex h-screen flex-col bg-deep-space text-text-primary">
      <header className="flex items-center gap-4 border-b border-border bg-midnight px-4 py-3">
        <p className="shrink-0 text-sm font-semibold tracking-[0.2em]">
          WORLDOS
          <span className="ml-3 hidden font-mono text-xs font-normal text-text-secondary lg:inline">
            global digital twin · Phase 3 frontend
          </span>
        </p>
        <GlobalSearch />
        <p className="ml-auto hidden shrink-0 font-mono text-xs text-cyan-accent md:block">
          Baseline world
        </p>
      </header>

      <div className="flex min-h-0 flex-1">
        <nav aria-label="Primary" className="w-56 shrink-0 overflow-y-auto border-r border-border bg-midnight p-3">
          <ul className="space-y-1">
            {NAV_SECTIONS.map((section) => (
              <li key={section}>
                <button
                  type="button"
                  onClick={() => setActiveSection(section)}
                  aria-current={section === activeSection ? "page" : undefined}
                  className={`w-full rounded px-3 py-2 text-left text-sm transition-colors ${
                    section === activeSection
                      ? "bg-elevated text-text-primary"
                      : "text-text-secondary hover:bg-panel hover:text-text-primary"
                  }`}
                >
                  {section}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        <main className="flex min-w-0 flex-1 flex-col p-4">
          {activeSection === "Overview" && <Dashboard />}
          {activeSection === "World Explorer" && <WorldExplorer />}
          {activeSection === "Systems" && <SystemsBrowser />}
          {activeSection === "World Intelligence" && <WorldIntelligence />}
          {activeSection === "Simulation Lab" && <SimulationLab />}
          {activeSection === "Timeline" && <TimelineView />}
          {activeSection === "Research" && <ResearchCenter />}
          {activeSection === "Data Sources" && <DataSourcesPanel />}
          {PLACEHOLDER_PHASE[activeSection] && (
            <div className="overflow-y-auto">
              <h1 className="text-xl font-semibold">{activeSection}</h1>
              <p className="mt-2 max-w-prose text-sm text-text-secondary">
                {PLACEHOLDER_PHASE[activeSection]}
              </p>
            </div>
          )}
        </main>

        <aside className="w-80 shrink-0 space-y-4 overflow-y-auto border-l border-border bg-midnight p-4">
          <EntityInspector />
          <BackendStatus />
          <section className="rounded-md border border-border bg-panel p-4">
            <h2 className="text-sm font-semibold tracking-wide">Data integrity</h2>
            <p className="mt-2 text-sm text-text-secondary">
              Every world value carries OBSERVED / ESTIMATED / SIMULATED /
              UNKNOWN status with unit, timestamp, coverage, and source
              (§4.10). Simulated results are never presented as observations.
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
}
