"""Dependency graph engine (WORLDOS.md §1.5 Module 4, §6.2 Phase 6).

Pure graph logic over DependencySpec records (loaded from the registry by
the backend): adjacency building, bounded impact propagation with time
delays and damped feedback cycles, and cycle detection.

Propagation is deliberately simple and fully documented (see assumptions
on PropagationResult): percent-to-percent linear elasticities along each
dependency, delays accumulate along paths, multiple paths to the same
variable/offset superpose linearly, and revisiting a variable already on
the current path (a feedback loop) is damped by ``feedback_damping`` per
extra traversal and bounded by ``max_depth``.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DependencySpec:
    source_code: str
    target_code: str
    relationship_type: str
    influence_direction: str  # "positive" | "negative"
    elasticity: float  # magnitude; sign comes from influence_direction
    time_delay_years: int = 0
    confidence_level: float | None = None
    validation_status: str = "assumed_v1"
    dependency_id: str | None = None


@dataclass(frozen=True)
class ImpactRecord:
    variable_code: str
    effect_percent: float
    arrival_offset_years: int
    hops: int
    path: tuple[str, ...]


@dataclass(frozen=True)
class PropagationResult:
    start_code: str
    change_percent: float
    impacts: tuple[ImpactRecord, ...]
    cycles_detected: tuple[tuple[str, ...], ...]
    assumptions: tuple[str, ...]


def _sign(direction: str) -> float:
    normalized = direction.strip().lower()
    if normalized in {"positive", "+", "pos"}:
        return 1.0
    if normalized in {"negative", "-", "neg"}:
        return -1.0
    raise ValueError(f"unknown influence_direction: {direction!r}")


def build_graph(
    dependencies: list[DependencySpec],
) -> dict[str, list[DependencySpec]]:
    graph: dict[str, list[DependencySpec]] = {}
    for dep in dependencies:
        graph.setdefault(dep.source_code, []).append(dep)
        graph.setdefault(dep.target_code, [])
    return graph


def find_cycles(
    dependencies: list[DependencySpec], max_cycle_length: int = 6
) -> list[tuple[str, ...]]:
    """Enumerate simple cycles (DFS from each start node, bounded length).

    Each cycle is returned once, rotated to start at its smallest code.
    """
    graph = build_graph(dependencies)
    found: set[tuple[str, ...]] = set()

    def visit(start: str, current: str, path: list[str]) -> None:
        for dep in graph.get(current, []):
            target = dep.target_code
            if target == start and len(path) >= 2:
                cycle = tuple(path)
                pivot = cycle.index(min(cycle))
                found.add(cycle[pivot:] + cycle[:pivot])
            elif target not in path and len(path) < max_cycle_length:
                visit(start, target, [*path, target])

    for node in graph:
        visit(node, node, [node])
    return sorted(found)


def propagate(
    dependencies: list[DependencySpec],
    start_code: str,
    change_percent: float,
    max_depth: int = 6,
    feedback_damping: float = 0.5,
    max_expansions: int = 10_000,
) -> PropagationResult:
    """Propagate a percent change at ``start_code`` downstream.

    Returns per-variable impacts (aggregated by variable + arrival offset),
    detected cycles encountered, and the assumptions made — callers must
    surface all three (§7.2.9: no bare numbers without their basis).
    """
    graph = build_graph(dependencies)
    if start_code not in graph:
        raise ValueError(f"unknown variable code: {start_code!r}")
    if not 0.0 < feedback_damping <= 1.0:
        raise ValueError("feedback_damping must be in (0, 1]")

    # (variable, offset) -> [effect_percent, hops, path]
    aggregated: dict[tuple[str, int], ImpactRecord] = {}
    cycles: set[tuple[str, ...]] = set()
    expansions = 0

    # Queue entries: (code, effect_pct, depth, offset_years, path)
    queue: list[tuple[str, float, int, int, tuple[str, ...]]] = [
        (start_code, float(change_percent), 0, 0, (start_code,))
    ]
    while queue and expansions < max_expansions:
        expansions += 1
        code, effect, depth, offset, path = queue.pop(0)
        if depth >= max_depth:
            continue
        for dep in graph.get(code, []):
            target = dep.target_code
            target_effect = effect * _sign(dep.influence_direction) * dep.elasticity
            target_offset = offset + max(dep.time_delay_years, 0)
            target_path = (*path, target)

            factor = 1.0
            if target in path:
                revisits = path.count(target)
                factor = feedback_damping**revisits
                cycle_nodes = path[path.index(target) :] + (target,)
                pivot = cycle_nodes.index(min(cycle_nodes[:-1])) if len(cycle_nodes) > 1 else 0
                normalized = cycle_nodes[pivot:-1] + cycle_nodes[:pivot] if len(cycle_nodes) > 1 else cycle_nodes
                cycles.add(tuple(normalized))
                if revisits >= 2:
                    continue  # feedback exhausted for this path

            key = (target, target_offset)
            existing = aggregated.get(key)
            if existing is None:
                aggregated[key] = ImpactRecord(
                    variable_code=target,
                    effect_percent=target_effect * factor,
                    arrival_offset_years=target_offset,
                    hops=depth + 1,
                    path=target_path,
                )
            else:
                aggregated[key] = ImpactRecord(
                    variable_code=target,
                    effect_percent=existing.effect_percent + target_effect * factor,
                    arrival_offset_years=target_offset,
                    hops=existing.hops,
                    path=existing.path,
                )
            queue.append((target, target_effect * factor, depth + 1, target_offset, target_path))

    impacts = tuple(
        sorted(
            aggregated.values(),
            key=lambda r: (r.arrival_offset_years, r.variable_code, r.hops),
        )
    )
    return PropagationResult(
        start_code=start_code,
        change_percent=float(change_percent),
        impacts=impacts,
        cycles_detected=tuple(sorted(cycles)),
        assumptions=(
            "Linear percent-to-percent elasticity propagation along each dependency; "
            "elasticities/directions/delays come from the registry (validation_status per dependency).",
            f"Time delays accumulate along paths; feedback loops damped by {feedback_damping:g} per revisit, bounded at depth {max_depth}.",
            "Multiple paths to the same variable and offset superpose linearly.",
            "Impacts are relative percent changes from each variable's own baseline, not absolute levels.",
        ),
    )
