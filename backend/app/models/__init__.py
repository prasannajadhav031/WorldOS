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
from app.models.registry import DependencyEdge, GeographicRegion, WorldEntity

__all__ = [
    "DataStatus",
    "OperationalStatus",
    "WorldLayer",
    "EntityType",
    "PhysicalVariable",
    "GeographicRegion",
    "WorldEntity",
    "DependencyEdge",
    "DataSource",
    "IngestionJob",
    "DataQualityReport",
    "Observation",
    "ObservationMetadata",
]
