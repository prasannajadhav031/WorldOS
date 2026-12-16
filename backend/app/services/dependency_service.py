"""Dependency registry writes + graph/impact adaptation (Phase 6).

Registry rows are converted to pure ``simulation.dependencies`` specs for
the engine; elasticity magnitudes come from ``parameter_definition``
(defaulting to 1.0 with a warning when absent/invalid — never silently).
Constraint checks (§6.2): references must resolve, source != target
(schema + service for PATCH), delays are non-negative (schema), and
duplicate (source, target, relationship_type) triples conflict (409).
"""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from fastapi import HTTPException, status  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.models.registry import Dependency  # noqa: E402
from app.repositories import dependencies as dep_repo  # noqa: E402
from app.repositories import models as models_repo  # noqa: E402
from app.repositories import ontology as ontology_repo  # noqa: E402
from app.schemas.analytics import DependencyImpactOut  # noqa: E402
from app.schemas.dependencies import (  # noqa: E402
    DependencyCreate,
    DependencyGraphOut,
    DependencyUpdate,
    GraphEdgeOut,
    GraphNodeOut,
)
from simulation.dependencies.engine import DependencySpec, propagate  # noqa: E402


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail
    )


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _validate_refs(db: Session, payload: DependencyCreate | DependencyUpdate, partial: bool) -> None:
    data = payload.model_dump(exclude_unset=partial)
    source_id = data.get("source_variable_id")
    target_id = data.get("target_variable_id")
    if source_id is not None and ontology_repo.get_variable(db, source_id) is None:
        raise _unprocessable("source_variable_id not found")
    if target_id is not None and ontology_repo.get_variable(db, target_id) is None:
        raise _unprocessable("target_variable_id not found")
    if data.get("model_id") is not None and models_repo.get_model(db, data["model_id"]) is None:
        raise _unprocessable("model_id not found")


def create_dependency(db: Session, payload: DependencyCreate) -> Dependency:
    _validate_refs(db, payload, partial=False)
    if (
        dep_repo.get_by_triple(
            db,
            payload.source_variable_id,
            payload.target_variable_id,
            payload.relationship_type,
        )
        is not None
    ):
        raise _conflict("a dependency with this source/target/relationship_type already exists")
    return dep_repo.create_dependency(db, Dependency(**payload.model_dump()))


def update_dependency(
    db: Session, dependency: Dependency, payload: DependencyUpdate
) -> Dependency:
    _validate_refs(db, payload, partial=True)
    changes = payload.model_dump(exclude_unset=True)
    new_source = changes.get("source_variable_id", dependency.source_variable_id)
    new_target = changes.get("target_variable_id", dependency.target_variable_id)
    new_type = changes.get("relationship_type", dependency.relationship_type)
    if new_source == new_target:
        raise _unprocessable("source_variable_id and target_variable_id must differ")
    clash = dep_repo.get_by_triple(db, new_source, new_target, new_type)
    if clash is not None and clash.id != dependency.id:
        raise _conflict("a dependency with this source/target/relationship_type already exists")
    for field, value in changes.items():
        setattr(dependency, field, value)
    return dep_repo.save_dependency(db, dependency)


def _specs(db: Session) -> tuple[list[DependencySpec], list[str]]:
    warnings: list[str] = []
    specs: list[DependencySpec] = []
    for dep in dep_repo.list_dependencies(db):
        params = dep.parameter_definition or {}
        if "elasticity" not in params:
            warnings.append(
                f"dependency {dep.id} has no elasticity in parameter_definition; defaulted to 1.0"
            )
        specs.append(
            DependencySpec(
                source_code=dep.source_code or str(dep.source_variable_id),
                target_code=dep.target_code or str(dep.target_variable_id),
                relationship_type=dep.relationship_type,
                influence_direction=dep.influence_direction,
                elasticity=dep.elasticity,
                time_delay_years=dep.time_delay_years,
                confidence_level=dep.confidence_level,
                validation_status=dep.validation_status,
                dependency_id=str(dep.id),
            )
        )
    return specs, warnings


def graph_payload(db: Session) -> DependencyGraphOut:
    dependencies = dep_repo.list_dependencies(db)
    variables = {}
    for dep in dependencies:
        for variable in (dep.source_variable, dep.target_variable):
            if variable is not None:
                variables[variable.id] = variable
    nodes = [
        GraphNodeOut(
            id=v.id,
            variable_code=v.variable_code,
            name=v.name,
            unit=v.unit,
            layer_id=v.layer_id,
        )
        for v in sorted(variables.values(), key=lambda var: var.variable_code)
    ]
    edges = [
        GraphEdgeOut(
            id=dep.id,
            source_variable_id=dep.source_variable_id,
            target_variable_id=dep.target_variable_id,
            source_code=dep.source_code,
            target_code=dep.target_code,
            relationship_type=dep.relationship_type,
            influence_direction=dep.influence_direction,
            elasticity=dep.elasticity,
            time_delay_years=dep.time_delay_years,
            confidence_level=dep.confidence_level,
            validation_status=dep.validation_status,
        )
        for dep in dependencies
    ]
    return DependencyGraphOut(nodes=nodes, edges=edges)


def estimate_impact(
    db: Session,
    variable_code: str,
    variable_name: str,
    change_percent: float,
    region_code: str | None,
    max_depth: int,
) -> DependencyImpactOut:
    specs, warnings = _specs(db)
    names = {n.variable_code: n.name for n in graph_payload(db).nodes}
    result = propagate(specs, variable_code, change_percent, max_depth=max_depth)
    return DependencyImpactOut(
        variable_code=variable_code,
        variable_name=variable_name,
        change_percent=change_percent,
        region_code=region_code,
        impacts=[
            {
                "variable_code": impact.variable_code,
                "name": names.get(impact.variable_code, impact.variable_code),
                "effect_percent": impact.effect_percent,
                "arrival_offset_years": impact.arrival_offset_years,
                "hops": impact.hops,
                "path": list(impact.path),
            }
            for impact in result.impacts
        ],
        cycles_detected=[list(cycle) for cycle in result.cycles_detected],
        assumptions=list(result.assumptions),
        warnings=warnings,
    )
