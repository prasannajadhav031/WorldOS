"""ORM models. Importing this package registers all tables on Base.metadata
(required for Alembic autogenerate and create_all)."""

from app.models.data import (
    DataQualityReport,
    DataSource,
    IngestionJob,
    Observation,
    ObservationMetadata,
)
from app.models.enums import DataStatus, OperationalStatus
from app.models.ontology import EntityType, PhysicalVariable, WorldLayer
from app.models.registry import Dependency, DependencyEdge, GeographicRegion, WorldEntity
from app.models.simulation import (
    ModelParameter,
    ModelVersion,
    Scenario,
    ScenarioComparison,
    ScenarioIntervention,
    SimulationModel,
    SimulationResult,
    SimulationRun,
)

__all__ = [
    "DataStatus",
    "OperationalStatus",
    "WorldLayer",
    "EntityType",
    "PhysicalVariable",
    "GeographicRegion",
    "WorldEntity",
    "Dependency",
    "DependencyEdge",
    "DataSource",
    "IngestionJob",
    "DataQualityReport",
    "Observation",
    "ObservationMetadata",
    "SimulationModel",
    "ModelVersion",
    "ModelParameter",
    "SimulationRun",
    "SimulationResult",
    "Scenario",
    "ScenarioIntervention",
    "ScenarioComparison",
]
