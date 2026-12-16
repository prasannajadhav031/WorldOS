"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { listEntities } from "@/lib/api";
import { useShellStore } from "@/stores/shell-store";

/**
 * Global search (WORLDOS.md §4.5 top bar): searches the entity registry by
 * name via the backend `q` filter. Selecting a result opens it in the
 * World Explorer inspector.
 */
export function GlobalSearch() {
  const [query, setQuery] = useState("");
  const [focused, setFocused] = useState(false);
  const inspectEntity = useShellStore((state) => state.inspectEntity);

  const trimmed = query.trim();
  const resultsQuery = useQuery({
    queryKey: ["global-search", trimmed],
    queryFn: ({ signal }) => listEntities({ q: trimmed, limit: 8 }, signal),
    enabled: trimmed.length >= 2,
    retry: false,
  });

  const showPanel = focused && trimmed.length >= 2;

  return (
    <div className="relative w-full max-w-md">
      <label htmlFor="global-search-input" className="sr-only">
        Search entities
      </label>
      <input
        id="global-search-input"
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        onFocus={() => setFocused(true)}
        onBlur={() => window.setTimeout(() => setFocused(false), 150)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setQuery("");
        }}
        placeholder="Search entities by name…"
        className="w-full rounded border border-border bg-panel px-3 py-1.5 text-sm text-text-primary placeholder:text-text-secondary focus:border-scientific-blue focus:outline-none"
      />
      {showPanel && (
        <div className="absolute inset-x-0 top-full z-30 mt-1 rounded-md border border-border bg-panel shadow-lg">
          {resultsQuery.isPending && (
            <p className="px-3 py-2 text-xs text-warning">Searching…</p>
          )}
          {resultsQuery.isError && (
            <p className="px-3 py-2 text-xs text-critical">
              Search failed: {resultsQuery.error.message}
            </p>
          )}
          {resultsQuery.isSuccess && resultsQuery.data.length === 0 && (
            <p className="px-3 py-2 text-xs text-text-secondary">
              No entities match “{trimmed}”.
            </p>
          )}
          {resultsQuery.isSuccess && resultsQuery.data.length > 0 && (
            <ul>
              {resultsQuery.data.map((entity) => (
                <li key={entity.id}>
                  <button
                    type="button"
                    className="block w-full px-3 py-2 text-left hover:bg-elevated"
                    onMouseDown={() => {
                      inspectEntity(entity.id);
                      setQuery("");
                    }}
                  >
                    <span className="block text-sm text-text-primary">{entity.entity_name}</span>
                    <span className="block font-mono text-xs text-text-secondary">
                      {entity.entity_type_name ?? entity.entity_type_code ?? "Unknown type"}
                      {entity.layer_name ? ` · ${entity.layer_name}` : ""}
                      {entity.country_code ? ` · ${entity.country_code}` : ""}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
