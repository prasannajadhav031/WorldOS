"""Read/write access for scenarios, interventions, runs and results."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.simulation import (
    Scenario,
    ScenarioComparison,
    ScenarioIntervention,
    SimulationResult,
    SimulationRun,
)


def list_scenarios(db: Session, status_filter: str | None = None) -> list[Scenario]:
    stmt = select(Scenario).order_by(Scenario.created_at.desc())
    if status_filter is not None:
        stmt = stmt.where(Scenario.simulation_status == status_filter)
    return list(db.scalars(stmt))


def get_scenario(db: Session, scenario_id: uuid.UUID) -> Scenario | None:
    return db.get(Scenario, scenario_id)


def create_scenario(db: Session, scenario: Scenario) -> Scenario:
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return scenario


def save_scenario(db: Session, scenario: Scenario) -> Scenario:
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return scenario


def list_interventions(db: Session, scenario_id: uuid.UUID) -> list[ScenarioIntervention]:
    stmt = (
        select(ScenarioIntervention)
        .options(selectinload(ScenarioIntervention.target_variable))
        .where(ScenarioIntervention.scenario_id == scenario_id)
        .order_by(ScenarioIntervention.created_at.asc())
    )
    return list(db.scalars(stmt))


def create_intervention(db: Session, intervention: ScenarioIntervention) -> ScenarioIntervention:
    db.add(intervention)
    db.commit()
    db.refresh(intervention)
    loaded = db.scalar(
        select(ScenarioIntervention)
        .options(selectinload(ScenarioIntervention.target_variable))
        .where(ScenarioIntervention.id == intervention.id)
    )
    return loaded or intervention


def save_intervention(db: Session, intervention: ScenarioIntervention) -> ScenarioIntervention:
    db.add(intervention)
    db.commit()
    db.refresh(intervention)
    return intervention


def latest_run(
    db: Session, scenario_id: uuid.UUID, statuses: tuple[str, ...] | None = None
) -> SimulationRun | None:
    stmt = (
        select(SimulationRun)
        .where(SimulationRun.scenario_id == scenario_id)
        .order_by(SimulationRun.created_at.desc())
    )
    if statuses:
        stmt = stmt.where(SimulationRun.execution_status.in_(statuses))
    return db.scalars(stmt).first()


def create_comparison(db: Session, comparison: ScenarioComparison) -> ScenarioComparison:
    db.add(comparison)
    db.commit()
    db.refresh(comparison)
    return comparison


def list_comparisons(
    db: Session, alternative_scenario_id: uuid.UUID
) -> list[ScenarioComparison]:
    stmt = (
        select(ScenarioComparison)
        .where(ScenarioComparison.alternative_scenario_id == alternative_scenario_id)
        .order_by(ScenarioComparison.created_at.desc())
    )
    return list(db.scalars(stmt))


def results_for_run(db: Session, run_id: uuid.UUID) -> list[SimulationResult]:
    stmt = (
        select(SimulationResult)
        .where(SimulationResult.simulation_run_id == run_id)
        .order_by(SimulationResult.variable_id, SimulationResult.simulation_timestamp)
    )
    results = list(db.scalars(stmt))
    # Chronological ordering within each variable is by simulation year,
    # which is encoded in uncertainty_metadata by the orchestrator service.
    return results
