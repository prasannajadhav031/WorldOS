"use client";

import { BackendStatus } from "@/components/backend-status";
import { NAV_SECTIONS, useShellStore, type NavSection } from "@/stores/shell-store";

/**
 * App shell per WORLDOS.md §4.5: top bar, left sidebar navigation (§3.2),
 * center workspace, right inspector. Sections beyond Overview are honest
 * placeholders naming the phase that delivers them — no fake functionality
 * (§4.12: every interactive element must have a functional purpose).
 */
const SECTION_PHASE: Record<NavSection, string> = {
  Overview: "TASK 01 foundation — repository, API health, and this shell.",
  "World Explorer": "Phase 3 — interactive globe (CesiumJS, LOD/clustering per §4.6).",
  "World Intelligence": "Phase 4 — indicators with provenance and OBSERVED/ESTIMATED labels.",
  Systems: "Phase 1 — the twelve world layers, entities, and variables (TASK 02).",
  "Simulation Lab": "Phase 7 — alternative-reality workspace over isolated scenarios.",
  Scenarios: "Phase 7 — scenario creation, interventions, async runs (§2.6).",
  Timeline: "Phase 8 — baseline vs alternative timelines and playback.",
  Research: "Phase 8/9 — experiments, model registry, validation reports.",
  "Data Sources": "Phase 2/4 — dataset catalogue with licence and quality metadata.",
  Settings: "Later phase — profile, workspaces, and access permissions (§3.4 Screen 15).",
};

export function AppShell() {
  const activeSection = useShellStore((state) => state.activeSection);
  const setActiveSection = useShellStore((state) => state.setActiveSection);

  return (
    <div className="flex min-h-screen flex-col bg-deep-space text-text-primary">
      <header className="flex items-center justify-between border-b border-border bg-midnight px-4 py-3">
        <p className="text-sm font-semibold tracking-[0.2em]">
          WORLDOS
          <span className="ml-3 font-mono text-xs font-normal text-text-secondary">
            global digital twin · TASK 01 foundation
          </span>
        </p>
        <p className="font-mono text-xs text-cyan-accent">Baseline world</p>
      </header>

      <div className="flex flex-1">
        <nav aria-label="Primary" className="w-56 shrink-0 border-r border-border bg-midnight p-3">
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

        <main className="flex-1 p-6">
          <h1 className="text-xl font-semibold">{activeSection}</h1>
          <p className="mt-2 max-w-prose text-sm text-text-secondary">
            {SECTION_PHASE[activeSection]}
          </p>
          {activeSection === "Overview" && (
            <div className="mt-6 grid max-w-4xl gap-4 md:grid-cols-2">
              <section className="rounded-md border border-border bg-panel p-4">
                <h2 className="text-sm font-semibold tracking-wide">What is built (TASK 01)</h2>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-text-secondary">
                  <li>Repository layout (§6.3) with frontend/backend/simulation/data</li>
                  <li>FastAPI backend with <span className="font-mono text-xs">GET /api/v1/health</span></li>
                  <li>PostgreSQL/PostGIS + TimescaleDB + Redis via Docker Compose</li>
                  <li>Alembic migrations wired (tables arrive in TASK 02)</li>
                  <li>Automated tests: pytest (backend) + Vitest (frontend)</li>
                </ul>
              </section>
              <section className="rounded-md border border-border bg-panel p-4">
                <h2 className="text-sm font-semibold tracking-wide">Next</h2>
                <p className="mt-2 text-sm text-text-secondary">
                  TASK 02 — world ontology and entity registry: twelve layers, entity
                  types, variables, data-status classifications, and registry APIs (§7.5).
                </p>
              </section>
            </div>
          )}
        </main>

        <aside className="w-80 shrink-0 space-y-4 border-l border-border bg-midnight p-4">
          <BackendStatus />
          <section className="rounded-md border border-border bg-panel p-4">
            <h2 className="text-sm font-semibold tracking-wide">Data integrity</h2>
            <p className="mt-2 text-sm text-text-secondary">
              Every world value will carry OBSERVED / ESTIMATED / SIMULATED / UNKNOWN
              status with unit, timestamp, coverage, and source (§4.10). Simulated
              results are never presented as observations.
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
}
