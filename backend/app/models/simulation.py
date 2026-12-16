"""Model registry, scenario and execution-record models (WORLDOS.md §5.10, §5.11).

Phase 7 completes §5.11: scenarios/interventions/comparisons tables, and
``simulation_runs.scenario_id`` gains its FK to scenarios (null for
Phase 5 validation runs).
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SimulationModel(Base):
    __tablename__ = "simulation_models"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    model_code: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    model_name: Mapped[str] = mapped_column(String(255))
    model_category: Mapped[str] = mapped_column(String(128), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(128), nullable=True)
    owner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    versions: Mapped[list["ModelVersion"]] = relationship(
        back_populates="model", cascade="all, delete-orphan"
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint("model_id", "version_number", name="uq_model_versions_model_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("simulation_models.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[str] = mapped_column(String(64))
    code_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    formulation: Mapped[str | None] = mapped_column(Text, nullable=True)
    assumptions: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    input_schema: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    output_schema: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    calibration_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    validation_metrics: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    supported_resolution: Mapped[str | None] = mapped_column(String(128), nullable=True)
    known_limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    model: Mapped[SimulationModel] = relationship(back_populates="versions")
    parameters: Mapped[list["ModelParameter"]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )


class ModelParameter(Base):
    __tablename__ = "model_parameters"
    __table_args__ = (
        UniqueConstraint("model_version_id", "parameter_name", name="uq_model_parameters_version_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    model_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("model_versions.id", ondelete="CASCADE"), index=True
    )
    parameter_name: Mapped[str] = mapped_column(String(128))
    default_value: Mapped[object] = mapped_column(JSONType)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    constraints: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    version: Mapped[ModelVersion] = relationship(back_populates="parameters")


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # Nullable: scenario runs execute several models; the demand-model
    # version is bound at execution time for traceability (Phase 7).
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    execution_kind: Mapped[str] = mapped_column(String(32), default="validation")
    execution_status: Mapped[str] = mapped_column(String(32), default="running", index=True)
    execution_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    execution_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    execution_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    checkpoint_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    reproducibility_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class Scenario(Base):
    """An isolated alternative-reality scenario (§5.11).

    Scenario execution never writes to the baseline observation tables;
    results live in simulation_runs/results under this scenario (§2.5).
    """

    __tablename__ = "scenarios"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True, index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    scenario_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_reference: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    simulation_duration: Mapped[int | None] = mapped_column(nullable=True)
    simulation_status: Mapped[str] = mapped_column(
        String(32), default="draft", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    interventions: Mapped[list["ScenarioIntervention"]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan"
    )


class ScenarioIntervention(Base):
    __tablename__ = "scenario_interventions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scenarios.id", ondelete="CASCADE"), index=True
    )
    target_variable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("physical_variables.id", ondelete="RESTRICT"), index=True
    )
    target_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("world_entities.id", ondelete="SET NULL"), nullable=True
    )
    target_region_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("geographic_regions.id", ondelete="SET NULL"), nullable=True
    )
    intervention_type: Mapped[str] = mapped_column(String(64))
    original_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    modified_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    change_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    effective_start: Mapped[str | None] = mapped_column(String(64), nullable=True)
    effective_end: Mapped[str | None] = mapped_column(String(64), nullable=True)
    assumptions: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    scenario: Mapped[Scenario] = relationship(back_populates="interventions")
    target_variable: Mapped["PhysicalVariable"] = relationship("PhysicalVariable")

    @property
    def target_variable_code(self) -> str | None:
        return self.target_variable.variable_code if self.target_variable else None


class ScenarioComparison(Base):
    __tablename__ = "scenario_comparisons"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    baseline_scenario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scenarios.id", ondelete="CASCADE"), index=True
    )
    alternative_scenario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scenarios.id", ondelete="CASCADE"), index=True
    )
    comparison_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    simulation_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="CASCADE"), index=True
    )
    variable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("physical_variables.id", ondelete="RESTRICT"), index=True
    )
    entity_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("world_entities.id", ondelete="SET NULL"), nullable=True
    )
    region_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("geographic_regions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    simulated_value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(64))
    simulation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    uncertainty_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    quality_status: Mapped[str] = mapped_column(String(32), default="SIMULATED")
