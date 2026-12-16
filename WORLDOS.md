# WORLDOS
## A Global Digital Twin and Interactive Alternative-Reality Simulation Engine

**Full Name:** World Operating System  
**Project Category:** Artificial Intelligence, Digital Twin, Scientific Computing, Geospatial Intelligence and Complex Systems Simulation  
**Project Status:** Research, Architecture and Development Planning  
**Document Version:** 1.0  
**Development Philosophy:** Model the real world, connect its systems and simulate the consequences of changing them.

---

# DOCUMENT 01 — PRODUCT REQUIREMENTS DOCUMENT (PRD)

## 1.1 Product Overview

WORLDOS is a global digital twin and interactive alternative-reality simulation platform designed to represent Earth and human civilization as interconnected computational systems.

The platform will maintain a continuously updated baseline representation of the real world using available observations, public datasets, scientific models and statistical estimates.

Users will be able to interact with this representation, change variables, introduce policies, simulate events and investigate the possible consequences across interconnected systems.

WORLDOS is not simply a 3D globe, geographical information system, global statistics dashboard or AI chatbot.

It is intended to become an integrated environment for understanding and experimenting with complex real-world systems.

## 1.2 Product Vision

Build a computational representation of the world that allows users to explore two realities:

1. The Baseline World — the observed and estimated representation of the actual world.
2. The Alternative World — a simulated version of the world in which users can change conditions and explore possible outcomes.

The central question:

"If we change something in the world, what else could change, how could those changes propagate, where could they occur, how long might they take, and how confident can we be in the result?"

## 1.3 Problem Statement

Existing global information platforms generally focus on specific domains.

Examples include:
- Weather platforms.
- Satellite tracking platforms.
- Economic databases.
- Population databases.
- Energy dashboards.
- Geospatial systems.
- Infrastructure databases.
- Climate models.
- Supply-chain analytics.

These systems provide valuable information but do not necessarily provide a unified environment for exploring interactions between all these domains.

WORLDOS aims to connect these systems through a common data architecture, world ontology, dependency graph and hybrid simulation engine.

## 1.4 Target Users

### Primary users
- Scientific researchers.
- Systems engineers.
- Economists.
- Environmental researchers.
- Government policy analysts.
- Infrastructure planners.
- Data scientists.
- AI researchers.

### Secondary users
- University students.
- Educators.
- Technology enthusiasts.
- Strategic planners.
- Research institutions.
- Organizations studying complex systems.

## 1.5 Core Product Modules

### Module 1: World Explorer

A global interactive environment that displays the digital representation of Earth.

Capabilities:
- Interactive 3D Earth.
- Zoom from global to regional and local levels.
- Country and administrative boundaries.
- Terrain and geographical visualization.
- Infrastructure visualization.
- Environmental layers.
- Population and demographic overlays.
- Technology and device distribution estimates.
- Time-based exploration.
- Entity inspection.

### Module 2: World Intelligence

A central interface for exploring the current world state.

Capabilities:
- Global indicators.
- Environmental statistics.
- Population statistics.
- Economic indicators.
- Energy statistics.
- Infrastructure information.
- Technology inventory estimates.
- Satellite inventory.
- Historical trends.
- Data-source transparency.
- Observation timestamps.
- Data confidence and quality indicators.

### Module 3: World Entity Registry

A structured registry of real-world entities.

Entity categories:

1. Space objects.
2. Atmospheric systems.
3. Water systems.
4. Geological systems.
5. Ecological systems.
6. Human population.
7. Buildings and infrastructure.
8. Technology and electronic devices.
9. Energy infrastructure.
10. Industrial facilities.
11. Economic entities.
12. Government and institutions.

Each entity must support identification, geographic location, attributes, relationships, temporal state and data provenance.

### Module 4: World Dependency Engine

Represents the relationships between world systems.

Examples:

- Weather → Electricity Generation.
- Electricity → Industrial Production.
- Industrial Production → Employment.
- Employment → Household Income.
- Household Income → Consumption.
- Consumption → Production Demand.
- Production → Energy Demand.
- Energy Demand → Emissions.

Each dependency must have a defined relationship, mathematical or behavioural rule, applicable time delay, geographic scope and confidence level.

### Module 5: Simulation Engine

The computational engine that executes world models.

Supported approaches:
- Physics-based simulation.
- Agent-based simulation.
- Network-flow simulation.
- Economic modelling.
- Discrete-event simulation.
- Machine-learning forecasting.
- Hybrid simulation.

### Module 6: Alternative Reality Engine

The central experimentation environment.

Users can:
- Create a scenario.
- Select a baseline date.
- Choose a geographic region.
- Change one or more variables.
- Introduce a policy or event.
- Define simulation duration.
- Execute the simulation.
- Observe cascading consequences.
- Compare baseline and alternative outcomes.
- Save and duplicate scenarios.

### Module 7: World Timeline

A time-based representation of world states.

Capabilities:
- Historical world state.
- Current observed baseline.
- Future simulation.
- Timeline playback.
- Event markers.
- Scenario comparison.
- Historical backtesting.

Historical and simulated states must remain clearly distinguished.

### Module 8: Research and Analytics

Capabilities:
- Simulation reports.
- Dependency analysis.
- Sensitivity analysis.
- Uncertainty visualization.
- Model validation.
- Historical comparisons.
- Exportable research results.

## 1.6 The Twelve World Layers

The application must support a common framework for the following twelve layers.

| Layer | System |
|---|---|
| 01 | Space and Orbital Environment |
| 02 | Atmosphere and Air Composition |
| 03 | Oceans, Water and Hydrology |
| 04 | Land, Geology and Natural Resources |
| 05 | Biosphere and Ecological Systems |
| 06 | Human Population and Society |
| 07 | Buildings, Cities and Physical Infrastructure |
| 08 | Technology and Electronic Devices |
| 09 | Energy and Electricity Systems |
| 10 | Manufacturing, Industry and Supply Chains |
| 11 | Global Economy and Finance |
| 12 | Government, Institutions and Geopolitics |

Each layer must have its own data definitions, models, update frequencies, dependencies and visualization options.

## 1.7 User Stories

### World exploration
- As a user, I want to explore Earth in 3D.
- As a user, I want to select a country and inspect its systems.
- As a user, I want to view environmental and infrastructure layers.
- As a user, I want to inspect an individual registered entity.

### World intelligence
- As a user, I want to see global statistics.
- As a user, I want to understand where a statistic originated.
- As a user, I want to distinguish observations from estimates.

### Simulation
- As a user, I want to modify a world variable.
- As a user, I want to create an alternative scenario.
- As a user, I want to see which systems are affected.
- As a user, I want to compare the simulated outcome with the baseline.

### Research
- As a researcher, I want to inspect model assumptions.
- As a researcher, I want to examine uncertainty.
- As a researcher, I want to reproduce a previous experiment.
- As a researcher, I want to export simulation results.

## 1.8 MVP Definition

The first release must demonstrate the central WORLDOS concept.

It will not attempt to simulate all twelve world layers simultaneously.

### Recommended MVP: Energy + Economy + Environment

Initial geographic scope: One country, with India as the proposed starting candidate, subject to dataset availability and licensing.

Initial interconnected variables:

1. Electricity generation.
2. Electricity demand.
3. Fuel supply.
4. Power infrastructure.
5. Weather conditions.
6. Industrial electricity consumption.
7. Household electricity consumption.
8. Electricity prices.
9. Government energy taxes and subsidies.
10. Emissions.

### MVP experiment

"What happens if the government reduces fuel or electricity taxes?"

The system must:
- Load a historical baseline.
- Allow a user-defined intervention.
- Identify affected variables.
- Execute relevant models.
- Propagate effects through connected systems.
- Generate alternative outcomes.
- Display differences from baseline.
- Show assumptions and uncertainty.

## 1.9 Non-Functional Requirements

- Modular architecture.
- Extensible world ontology.
- Multi-resolution data support.
- Reproducible simulation.
- Secure authentication.
- Role-based access.
- Data provenance.
- Versioned models.
- Scenario isolation.
- Responsive interface.
- Automated testing.
- Observability.
- Efficient geospatial rendering.

## 1.10 Success Metrics

MVP success will be measured by:

- Successful integration of the initial datasets.
- Correct entity and variable registration.
- Validated dependency relationships.
- Reproducible simulation execution.
- Successful scenario branching.
- Baseline versus alternative comparison.
- Historical backtesting.
- Transparent uncertainty reporting.
- No critical security or data-integrity failures.

---

# DOCUMENT 02 — TECHNICAL REQUIREMENTS DOCUMENT (TRD)

## 2.1 Technical Vision

WORLDOS must use a modular, distributed and multi-model architecture.

The frontend, backend, data ingestion pipeline and simulation engine must operate as independent components.

The frontend must never be the source of truth for world data or simulation results.

## 2.2 Proposed Technology Stack

The following is the recommended initial implementation stack. It is a practical engineering proposal, not a restriction on future scientific modules.

### Frontend

- React.
- TypeScript.
- Next.js.
- Tailwind CSS.
- Three.js.
- CesiumJS.
- MapLibre.
- Deck.gl.
- Zustand or equivalent state management.
- TanStack Query.

Responsibilities:
- User interface.
- Interactive Earth.
- Geospatial rendering.
- Dashboard.
- Scenario configuration.
- Simulation visualization.
- Authentication interface.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- NumPy.
- Pandas.
- Polars.
- SciPy.
- Xarray.

Responsibilities:
- Business logic.
- API endpoints.
- Entity management.
- Data access.
- Simulation coordination.
- Scenario execution.
- Result processing.

### Database

Primary:
- PostgreSQL.

Geospatial:
- PostGIS.

Time-series:
- TimescaleDB.

Graph:
- Initially PostgreSQL relationship tables.
- Neo4j when graph complexity and workload justify it.

Analytical storage:
- Apache Parquet.
- Zarr.

Object storage:
- S3-compatible object storage.

### Simulation Technologies

- Mesa for agent-based simulation.
- SimPy for discrete-event simulation.
- NetworkX for network analysis.
- SciPy for numerical calculations.
- PyTorch for appropriate machine-learning models.
- Scikit-learn for statistical modelling.
- MLflow for model tracking.

Domain-specific scientific models must be integrated when required.

### Infrastructure

- Docker.
- Docker Compose for local development.
- Linux.
- Git.
- Redis for job coordination and caching.
- Celery or an equivalent background execution system.
- Automated testing.
- Structured logging.
- Monitoring.

### Deployment

Initial development:
- Local development environment.
- Docker-based services.

Production candidates:
- Frontend hosting.
- Container-based backend hosting.
- Managed PostgreSQL/PostGIS.
- Object storage.
- Dedicated simulation workers.

Deployment providers must be selected based on workload, pricing, data residency and operational requirements.

## 2.3 High-Level Architecture

WORLDOS must contain the following architectural components:

1. Frontend Application.
2. API Gateway.
3. Authentication and Authorization Service.
4. World Entity Registry.
5. Data Ingestion Service.
6. Data Normalization Service.
7. Geospatial Data Service.
8. Time-Series Data Service.
9. Relationship and Dependency Service.
10. Simulation Orchestrator.
11. Domain Simulation Modules.
12. Alternative Reality Engine.
13. Results and Analytics Service.
14. Model Registry.
15. Monitoring and Audit Service.

### Architecture Flow

Frontend  
↓  
API Gateway  
↓  
Application Services  
↓  
World Data Services  
↓  
Databases and Data Lake  
↓  
Simulation Orchestrator  
↓  
Domain Models  
↓  
Simulation Results  
↓  
Frontend Visualization

## 2.4 System Architecture Diagram

```mermaid
flowchart TB
    UI[WORLDOS Frontend]
    API[FastAPI Gateway]
    AUTH[Authentication Service]

    ING[Data Ingestion]
    NORM[Normalization Service]

    REG[World Entity Registry]
    GEO[Geospatial Service]
    TIME[Time Series Service]
    GRAPH[Dependency Service]

    DB[(PostgreSQL + PostGIS)]
    TS[(TimescaleDB)]
    LAKE[(Scientific Data Lake)]
    MODEL[Model Registry]

    ORCH[Simulation Orchestrator]
    PHYS[Physics Models]
    ECON[Economic Models]
    AGENT[Agent Based Models]
    NET[Network Flow Models]
    ML[Machine Learning Models]

    SCEN[Alternative Reality Engine]
    RESULTS[Results and Analytics]

    UI --> API
    API --> AUTH
    API --> REG
    API --> GEO
    API --> TIME
    API --> GRAPH

    ING --> NORM
    NORM --> DB
    NORM --> TS
    NORM --> LAKE

    REG --> DB
    GEO --> DB
    TIME --> TS
    GRAPH --> DB

    API --> SCEN
    SCEN --> ORCH

    ORCH --> MODEL
    ORCH --> PHYS
    ORCH --> ECON
    ORCH --> AGENT
    ORCH --> NET
    ORCH --> ML

    PHYS --> RESULTS
    ECON --> RESULTS
    AGENT --> RESULTS
    NET --> RESULTS
    ML --> RESULTS

    RESULTS --> SCEN
    SCEN --> API
```

## 2.5 Core Engineering Requirements

### Data ingestion

The system must:
- Connect to approved public datasets and APIs.
- Support scheduled data ingestion.
- Validate incoming records.
- Normalize units and formats.
- Record provenance.
- Preserve historical observations.
- Detect duplicate records.
- Flag missing and inconsistent values.
- Record licensing information.

### Data processing

The processing pipeline must:
- Standardize identifiers.
- Standardize measurement units.
- Handle time zones.
- Normalize geographic references.
- Validate spatial coordinates.
- Support different temporal resolutions.
- Support different spatial resolutions.
- Maintain quality flags.

### Simulation orchestration

The orchestrator must:
- Create simulation jobs.
- Load a selected baseline.
- Resolve model dependencies.
- Coordinate model execution.
- Maintain a simulation clock.
- Manage model-specific time steps.
- Exchange model outputs.
- Enforce relevant constraints.
- Store checkpoints.
- Track execution status.
- Preserve reproducibility.

### Scenario management

Each scenario must be isolated from the baseline and other scenarios.

A scenario must not modify the actual baseline world data.

## 2.6 API Design

Use REST APIs initially.

Base path:

`/api/v1`

### Authentication

- POST `/auth/register`
- POST `/auth/login`
- POST `/auth/logout`
- GET `/auth/me`

### World Explorer

- GET `/world/overview`
- GET `/world/regions`
- GET `/world/regions/{region_id}`
- GET `/world/layers`
- GET `/world/layers/{layer_id}`

### Entity Registry

- GET `/entities`
- GET `/entities/{entity_id}`
- POST `/entities`
- PATCH `/entities/{entity_id}`
- GET `/entities/{entity_id}/relationships`

### Variables

- GET `/variables`
- GET `/variables/{variable_id}`
- GET `/variables/{variable_id}/history`
- GET `/variables/{variable_id}/metadata`

### Dependencies

- GET `/dependencies`
- GET `/dependencies/{dependency_id}`
- GET `/dependencies/graph`

### Scenarios

- POST `/scenarios`
- GET `/scenarios`
- GET `/scenarios/{scenario_id}`
- PATCH `/scenarios/{scenario_id}`
- POST `/scenarios/{scenario_id}/interventions`
- POST `/scenarios/{scenario_id}/run`
- GET `/scenarios/{scenario_id}/status`
- GET `/scenarios/{scenario_id}/results`
- GET `/scenarios/{scenario_id}/compare`

### Models

- GET `/models`
- GET `/models/{model_id}`
- GET `/models/{model_id}/versions`

### Analytics

- GET `/analytics/global`
- GET `/analytics/regions/{region_id}`
- GET `/analytics/dependency-impact`

Long-running simulations must use asynchronous jobs rather than blocking HTTP requests.

## 2.7 Performance Requirements

Initial targets for the MVP:

- Standard API reads: target p95 under 500 ms for cached or indexed requests.
- Interactive interface: target 60 FPS on supported hardware for ordinary scenes.
- Scenario creation: target response under 1 second.
- Simulation execution: asynchronous, with progress reporting.
- Database queries: use appropriate indexes and query plans.
- Large geospatial datasets: use spatial tiling and level-of-detail rendering.

These are engineering targets, not guarantees. Actual performance must be benchmarked.

## 2.8 Security Requirements

- Secure authentication.
- Role-based access control.
- Input validation.
- API rate limiting.
- Secure secret management.
- Audit logging.
- Encrypted communication.
- Restricted infrastructure data access.
- Scenario execution isolation.
- Dataset licence enforcement.
- Protection against malicious data imports.

---

# DOCUMENT 03 — APPLICATION FLOW AND USER NAVIGATION

## 3.1 Navigation Philosophy

WORLDOS must feel like an operating environment for exploring and simulating the world.

The interface should prioritize the interactive world, with dashboards and analysis tools available around it.

The application must have a consistent global navigation structure.

## 3.2 Main Application Navigation

Primary navigation:

1. Overview.
2. World Explorer.
3. World Intelligence.
4. Systems.
5. Simulation Lab.
6. Scenarios.
7. Timeline.
8. Research.
9. Data Sources.
10. Settings.

## 3.3 Main Application Flow

```mermaid
flowchart TD
    START[Open WORLDOS]
    AUTH[Login / Signup]
    ONBOARD[Onboarding]
    DASH[World Overview]

    EXPLORE[World Explorer]
    INTEL[World Intelligence]
    SYSTEMS[World Systems]
    LAB[Simulation Lab]
    SCEN[Scenario Manager]
    TIME[World Timeline]
    RESEARCH[Research Center]

    START --> AUTH
    AUTH --> ONBOARD
    ONBOARD --> DASH

    DASH --> EXPLORE
    DASH --> INTEL
    DASH --> SYSTEMS
    DASH --> LAB
    DASH --> SCEN
    DASH --> TIME
    DASH --> RESEARCH

    EXPLORE --> SYSTEMS
    INTEL --> SYSTEMS
    SYSTEMS --> LAB

    LAB --> SCEN
    SCEN --> TIME
    TIME --> RESEARCH
```

## 3.4 Screen Specifications

### Screen 01 — Landing Page

Purpose:
Introduce WORLDOS and communicate its purpose.

Components:
- WORLDOS logo.
- Product introduction.
- Interactive Earth preview.
- Product capabilities.
- Simulation examples.
- Research vision.
- Login and launch buttons.

### Screen 02 — Authentication

Components:
- Login.
- Registration.
- Password recovery.
- Authentication status.
- Terms and privacy links.

### Screen 03 — Onboarding

Purpose:
Introduce the application.

Steps:
1. Welcome to WORLDOS.
2. Explore the baseline world.
3. Understand world layers.
4. Discover simulation capabilities.
5. Create a first scenario.

### Screen 04 — World Overview Dashboard

This is the primary application home.

Components:
- Interactive Earth preview.
- Global indicators.
- Twelve world-layer shortcuts.
- Latest data updates.
- Active scenarios.
- Recent experiments.
- System health.
- Data freshness indicators.

### Screen 05 — World Explorer

Components:
- Interactive globe.
- Zoom controls.
- Layer selection.
- Geographic search.
- Time selector.
- Entity selection.
- Geographic information panel.
- Layer legend.

User flow:

Select Earth → Select Region → Select Layer → Inspect Entity → View Data.

### Screen 06 — World Intelligence

Components:
- Global statistics.
- Environmental indicators.
- Economic indicators.
- Demographic indicators.
- Energy indicators.
- Historical charts.
- Regional comparisons.
- Source information.

### Screen 07 — World Systems

Displays the twelve major world layers.

Each system must provide:
- Description.
- Data availability.
- Registered entities.
- Variables.
- Data sources.
- Model availability.
- Dependencies.
- Validation status.

### Screen 08 — Entity Details

When an entity is selected:

Display:
- Entity identity.
- Category.
- Geographic location.
- Current state.
- Historical observations.
- Attributes.
- Related entities.
- Dependencies.
- Data source.
- Confidence.
- Last updated timestamp.

### Screen 09 — Simulation Lab

The primary alternative-reality workspace.

User flow:

1. Select baseline.
2. Select geographic scope.
3. Select world layer.
4. Select target variable.
5. Define intervention.
6. Set simulation duration.
7. Review assumptions.
8. Execute simulation.
9. Inspect results.

### Screen 10 — Scenario Results

Components:
- Baseline value.
- Simulated value.
- Absolute difference.
- Percentage difference.
- Geographic impact.
- Timeline.
- Dependency chain.
- Affected entities.
- Uncertainty range.
- Model information.

### Screen 11 — Scenario Comparison

Allow users to compare multiple scenarios.

Comparison dimensions:
- Variables.
- Geography.
- Time.
- Economic outcomes.
- Environmental outcomes.
- Infrastructure outcomes.
- Model assumptions.

### Screen 12 — World Timeline

Components:
- Historical timeline.
- Current baseline marker.
- Scenario timeline.
- Simulation playback.
- Event markers.
- Time-based charts.

### Screen 13 — Research Center

Components:
- Experiments.
- Model registry.
- Validation reports.
- Sensitivity analysis.
- Research exports.
- Saved datasets.

### Screen 14 — Data Sources

Components:
- Dataset catalogue.
- Provider.
- Licence.
- Geographic coverage.
- Temporal coverage.
- Update frequency.
- Last ingestion.
- Data quality.
- Processing status.

### Screen 15 — Settings

Components:
- User profile.
- Account security.
- Preferences.
- Visualization settings.
- Notifications.
- Workspace management.
- Access permissions.

## 3.5 Important Interaction Flows

### Flow A — Explore the atmosphere

World Overview → World Explorer → Atmosphere Layer → Select Region → Inspect Oxygen, CO2, Temperature or Pressure → View Data History.

### Flow B — Inspect a satellite

World Explorer → Space Layer → Select Satellite → Inspect Orbital Data → View Status and Position History.

### Flow C — Simulate a policy

Simulation Lab → Select Economic System → Select Country → Change Tax Variable → Review Dependencies → Run Simulation → Compare Outcomes.

### Flow D — Investigate cascading effects

Select Intervention → Dependency Graph → Identify Affected Systems → Execute Relevant Models → Inspect Propagation Timeline.

## 3.6 Error and Empty States

The application must explicitly handle:

- Dataset unavailable.
- No observations available.
- Entity not found.
- Simulation failed.
- Model not validated.
- Insufficient input data.
- Incompatible model time steps.
- Unsupported scenario intervention.
- Insufficient permissions.
- Missing geographic coverage.

Never silently substitute fabricated information.

---

# DOCUMENT 04 — UI/UX DESIGN BRIEF

## 4.1 Design Vision

WORLDOS should resemble a sophisticated scientific command environment for understanding Earth.

The visual experience should communicate:

- Intelligence.
- Scientific credibility.
- Precision.
- Scale.
- Interconnectivity.
- Exploration.
- Technological sophistication.

The design must not resemble a generic administration dashboard or a conventional social application.

## 4.2 Design Direction

Proposed design style:

**Scientific Intelligence Interface + Global Geospatial Command Center.**

Visual inspiration:
- Professional scientific visualization platforms.
- Modern geospatial software.
- Aerospace control interfaces.
- Data-intensive analytical applications.
- Minimalist technical dashboards.

These are visual references, not products to copy.

## 4.3 Colour Palette

Primary colours:

- Deep Space: `#080D16`
- Midnight Navy: `#101A2B`
- Panel Background: `#162235`
- Elevated Surface: `#1D2C40`
- Scientific Blue: `#4C9AFF`
- Electric Cyan: `#38D9E6`
- World Green: `#48C78E`
- Warning Amber: `#E9B44C`
- Critical Red: `#E76F72`
- Primary Text: `#F1F5F9`
- Secondary Text: `#98A9BC`
- Border: `#29394D`

Use colours consistently for data status and interactive states.

Colour must not be the only indicator of meaning.

## 4.4 Typography

Recommended:
- Inter for application text.
- Inter Medium for navigation.
- Inter SemiBold for headings.
- JetBrains Mono for technical values, coordinates and identifiers.

Typography should be clean and highly readable.

## 4.5 Application Layout

### Desktop layout

Three main areas:

LEFT SIDEBAR:
- Navigation.
- World layers.
- Systems.
- Saved scenarios.

CENTER:
- Interactive Earth.
- Main visualization.
- Maps and charts.

RIGHT INSPECTOR:
- Selected entity.
- Variables.
- Data sources.
- Dependencies.
- Actions.

TOP BAR:
- WORLDOS branding.
- Global search.
- Current world date.
- Baseline/scenario selector.
- Notifications.
- User profile.

BOTTOM TIMELINE:
- Historical date.
- Current state.
- Simulation time.
- Playback controls.

## 4.6 World Explorer Design

The globe must be the visual centerpiece.

Features:
- 3D Earth.
- Day/night rendering where supported by the data.
- Atmospheric visualization.
- Terrain.
- Geographic boundaries.
- Infrastructure markers.
- Layer overlays.
- Entity selection.
- Smooth zoom.
- Geographic search.

Use CesiumJS or an equivalent geospatial rendering engine.

Do not render every global entity simultaneously. Use spatial indexing, clustering, level of detail and viewport-based loading.

## 4.7 Dashboard Design

Dashboard should prioritize information hierarchy.

Suggested sections:

1. Global World Status.
2. Earth Visualization.
3. Twelve World Systems.
4. Environmental Intelligence.
5. Economic Intelligence.
6. Energy Intelligence.
7. Recent World Updates.
8. Active Simulations.
9. Data Quality.

Every numerical indicator should communicate:
- Value.
- Unit.
- Date.
- Geographic coverage.
- Observed or estimated status.
- Source.

## 4.8 Simulation Lab Design

The simulation environment must make interventions understandable.

Left panel:
- Geographic selection.
- System selection.
- Variable selection.
- Intervention settings.

Center:
- World visualization.
- Dependency graph.
- Simulation preview.

Right panel:
- Baseline values.
- Proposed changes.
- Assumptions.
- Model information.
- Uncertainty.

Bottom:
- Simulation timeline.
- Execution status.
- Results.

## 4.9 Data Visualization Rules

- Use line charts for temporal trends.
- Use bar charts for comparisons.
- Use heatmaps for spatial intensity.
- Use network graphs for dependencies.
- Use choropleth maps for geographic indicators.
- Use Sankey diagrams for material and energy flows.
- Use uncertainty bands when supported by the model.

Every chart must include units and relevant time ranges.

## 4.10 Status Design

WORLDOS must use consistent data status labels:

**OBSERVED** — Direct measurement or reliable report.

**ESTIMATED** — Statistical inference or estimation.

**SIMULATED** — Model-generated result.

**UNKNOWN** — Insufficient reliable information.

These labels must appear wherever users inspect important world values.

## 4.11 Responsive Design

Desktop:
Full scientific workspace.

Tablet:
Simplified world visualization and collapsible inspectors.

Mobile:
World overview, entity inspection and scenario monitoring.

Complex simulation configuration and research workflows should be optimized for desktop.

## 4.12 UX Principles

1. Data must be traceable.
2. Uncertainty must be visible.
3. Navigation must remain consistent.
4. Important actions must be reversible where appropriate.
5. Long-running jobs must show progress.
6. Complex information must be progressively disclosed.
7. Every interactive element must have a functional purpose.
8. The globe must remain responsive.
9. Empty states must explain missing data.
10. Simulated information must never be confused with actual world observations.

---

# DOCUMENT 05 — BACKEND SCHEMA AND DATA ARCHITECTURE

## 5.1 Database Philosophy

WORLDOS must not store the entire world inside one database table or one universal JSON object.

It requires a multi-model data architecture.

The recommended initial database foundation is PostgreSQL with PostGIS and TimescaleDB.

Additional specialized storage systems can be introduced as requirements grow.

## 5.2 Core Database Domains

1. Authentication.
2. World ontology.
3. Entity registry.
4. Geographic information.
5. Physical variables.
6. Time-series observations.
7. Data provenance.
8. Dependencies.
9. Models.
10. Scenarios.
11. Interventions.
12. Simulation execution.
13. Simulation results.
14. Audit history.

## 5.3 Authentication Tables

### users

- id: UUID primary key.
- email: Unique.
- password_hash: Nullable when external authentication is used.
- display_name.
- status.
- created_at.
- updated_at.

### roles

- id.
- name.
- description.

### user_roles

- user_id.
- role_id.

Initial roles:
- Administrator.
- Researcher.
- Analyst.
- Standard User.

### workspaces

- id.
- name.
- owner_id.
- visibility.
- created_at.

### workspace_members

- workspace_id.
- user_id.
- role_id.

## 5.4 World Ontology Tables

### world_layers

- id.
- layer_code.
- layer_name.
- description.
- status.
- created_at.

### entity_types

- id.
- layer_id.
- type_code.
- type_name.
- description.
- schema_definition.

### physical_variables

- id.
- variable_code.
- name.
- description.
- unit.
- data_type.
- layer_id.
- temporal_resolution.
- spatial_resolution.
- status.

## 5.5 Entity Registry

### world_entities

- id: UUID.
- external_id.
- entity_type_id.
- entity_name.
- description.
- country_code.
- administrative_region.
- geometry.
- latitude.
- longitude.
- operational_status.
- installation_date.
- last_observed_at.
- data_status.
- confidence_score.
- uncertainty_metadata.
- attributes: JSONB.
- created_at.
- updated_at.

Important:
Use persistent identifiers and preserve source-specific external identifiers.

Not all entities will have individually identifiable records.

## 5.6 Geographic Tables

### geographic_regions

- id.
- region_code.
- region_name.
- region_type.
- parent_region_id.
- country_code.
- geometry.
- area.
- created_at.

Supported geographic levels:
- Global.
- Continental.
- National.
- State or province.
- District.
- City.
- Custom region.

## 5.7 Observation and Time-Series Tables

### observations

- id.
- variable_id.
- entity_id: Nullable.
- region_id: Nullable.
- value.
- unit.
- observed_at.
- recorded_at.
- data_source_id.
- quality_flag.
- confidence_score.
- uncertainty_metadata.
- status.

For high-volume time-series data, use TimescaleDB hypertables or an appropriate analytical storage system.

### observation_metadata

- observation_id.
- measurement_method.
- spatial_resolution.
- temporal_resolution.
- altitude_or_depth.
- processing_method.
- additional_metadata.

## 5.8 Data Source Tables

### data_sources

- id.
- provider_name.
- dataset_name.
- description.
- source_url.
- licence.
- commercial_usage_allowed.
- attribution_required.
- update_frequency.
- geographic_coverage.
- temporal_coverage.
- format.
- last_ingested_at.
- status.

### ingestion_jobs

- id.
- data_source_id.
- job_status.
- started_at.
- completed_at.
- records_processed.
- records_rejected.
- error_message.

### data_quality_reports

- id.
- data_source_id.
- completeness_score.
- accuracy_status.
- freshness_status.
- missing_records.
- validation_errors.
- created_at.

## 5.9 Dependency Tables

### dependencies

- id.
- source_variable_id.
- target_variable_id.
- relationship_type.
- influence_direction.
- model_id.
- mathematical_rule.
- parameter_definition.
- time_delay.
- geographic_scope.
- confidence_level.
- evidence_reference.
- validation_status.

### dependency_edges

- id.
- source_entity_id.
- target_entity_id.
- relationship_type.
- relationship_strength.
- effective_from.
- effective_until.
- metadata.

Each dependency must have a documented causal or behavioural interpretation.

## 5.10 Model Registry Tables

### simulation_models

- id.
- model_name.
- model_category.
- description.
- domain.
- owner.
- status.
- created_at.

### model_versions

- id.
- model_id.
- version_number.
- code_reference.
- formulation.
- assumptions.
- input_schema.
- output_schema.
- calibration_metadata.
- validation_metrics.
- supported_resolution.
- known_limitations.
- created_at.

### model_parameters

- id.
- model_version_id.
- parameter_name.
- default_value.
- unit.
- constraints.
- description.

## 5.11 Scenario Tables

### scenarios

- id.
- workspace_id.
- created_by.
- scenario_name.
- description.
- baseline_reference.
- geographic_scope.
- start_time.
- simulation_duration.
- simulation_status.
- created_at.
- updated_at.

### scenario_interventions

- id.
- scenario_id.
- target_variable_id.
- target_entity_id.
- target_region_id.
- intervention_type.
- original_value.
- modified_value.
- change_percentage.
- effective_start.
- effective_end.
- assumptions.
- created_at.

### simulation_runs

- id.
- scenario_id.
- model_version_id.
- execution_status.
- execution_started_at.
- execution_completed_at.
- execution_duration.
- checkpoint_reference.
- error_message.
- reproducibility_hash.

### simulation_results

- id.
- simulation_run_id.
- variable_id.
- entity_id.
- region_id.
- simulated_value.
- unit.
- simulation_timestamp.
- uncertainty_metadata.
- quality_status.

### scenario_comparisons

- id.
- baseline_scenario_id.
- alternative_scenario_id.
- comparison_metadata.
- created_at.

## 5.12 Audit Tables

### audit_logs

- id.
- user_id.
- action.
- resource_type.
- resource_id.
- timestamp.
- metadata.

### model_execution_logs

- id.
- simulation_run_id.
- model_id.
- execution_stage.
- log_level.
- message.
- timestamp.

## 5.13 Entity Data Status

All values must use standardized data classifications:

- OBSERVED.
- ESTIMATED.
- SIMULATED.
- UNKNOWN.

Do not use a single confidence score as a substitute for uncertainty metadata.

Uncertainty should support appropriate representations such as ranges, distributions, intervals or qualitative limitations.

## 5.14 Database Relationships

```mermaid
erDiagram
    USERS ||--o{ WORKSPACES : owns
    WORKSPACES ||--o{ SCENARIOS : contains

    WORLD_LAYERS ||--o{ ENTITY_TYPES : defines
    ENTITY_TYPES ||--o{ WORLD_ENTITIES : classifies

    GEOGRAPHIC_REGIONS ||--o{ WORLD_ENTITIES : contains
    PHYSICAL_VARIABLES ||--o{ OBSERVATIONS : measures

    DATA_SOURCES ||--o{ OBSERVATIONS : provides
    DATA_SOURCES ||--o{ INGESTION_JOBS : supplies

    PHYSICAL_VARIABLES ||--o{ DEPENDENCIES : connects

    SCENARIOS ||--o{ SCENARIO_INTERVENTIONS : contains
    SCENARIOS ||--o{ SIMULATION_RUNS : executes

    SIMULATION_MODELS ||--o{ MODEL_VERSIONS : versions
    MODEL_VERSIONS ||--o{ SIMULATION_RUNS : executes

    SIMULATION_RUNS ||--o{ SIMULATION_RESULTS : generates
```

## 5.15 Data Storage Policy

Use the appropriate storage for each data category:

- PostgreSQL: Structured application and registry data.
- PostGIS: Geographic entities and geometries.
- TimescaleDB: High-volume time-series observations.
- Object storage: Large scientific datasets and simulation outputs.
- Parquet: Analytical datasets.
- Zarr: Multidimensional scientific arrays.
- Graph database: Complex relationships when justified by workload.

## 5.16 Critical Data Integrity Rules

1. Every observation must have a timestamp.
2. Every observation must have a unit.
3. Every observation must identify its source.
4. Estimated data must remain distinguishable from observed data.
5. Simulated results must reference their simulation run.
6. Every model must have a version.
7. Every scenario must reference its baseline.
8. Every intervention must have an explicit definition.
9. Data updates must preserve provenance.
10. Scenario execution must not overwrite baseline observations.
11. Missing data must not automatically become zero.
12. Geographic and temporal resolution must be recorded.

---

# DOCUMENT 06 — IMPLEMENTATION PLAN

## 6.1 Development Strategy

WORLDOS must be developed incrementally.

The development strategy is to build the data foundation first, then the initial world systems, then cross-system relationships, and finally the alternative-reality simulation engine.

The objective is to establish a working end-to-end product as early as possible without sacrificing scientific traceability.

## 6.2 Development Phases

### PHASE 0 — Project Foundation

Objectives:
- Create project repository.
- Define architecture.
- Create development environment.
- Establish coding conventions.
- Configure version control.
- Configure automated tests.
- Create initial documentation.

Deliverables:
- Repository.
- Architecture specification.
- Development environment.
- CI pipeline.
- Initial application skeleton.

### PHASE 1 — World Ontology

Objectives:
- Define twelve world layers.
- Define entity types.
- Define variables.
- Define units.
- Define geographic resolutions.
- Define temporal resolutions.
- Define relationship types.
- Define data status classifications.

Deliverables:
- World ontology.
- Entity schemas.
- Variable schemas.
- Relationship schemas.
- Data quality framework.

### PHASE 2 — Backend and Data Foundation

Objectives:
- Configure PostgreSQL.
- Configure PostGIS.
- Configure TimescaleDB.
- Create database migrations.
- Implement entity registry.
- Implement data source registry.
- Implement observation APIs.
- Implement geographic APIs.

Deliverables:
- Working backend.
- Database schema.
- Entity registry API.
- Data ingestion foundation.
- Data provenance system.

### PHASE 3 — Frontend Foundation

Objectives:
- Create application shell.
- Implement navigation.
- Build dashboard.
- Integrate interactive Earth.
- Implement global search.
- Implement entity inspector.
- Connect frontend to backend.

Deliverables:
- Functional WORLDOS interface.
- Interactive globe.
- Dashboard.
- World layer navigation.
- Entity detail interface.

### PHASE 4 — World Intelligence

Objectives:
- Integrate initial datasets.
- Create indicator services.
- Create historical charts.
- Implement regional filtering.
- Display source metadata.
- Implement observed/estimated labels.

Deliverables:
- World Intelligence dashboard.
- Dataset catalogue.
- Historical indicators.
- Regional exploration.

### PHASE 5 — Initial Domain Simulation

Start with the Energy + Economy + Environment vertical slice.

Objectives:
- Implement electricity supply and demand.
- Implement fuel variables.
- Implement weather inputs.
- Implement household and industrial demand.
- Implement electricity pricing relationships.
- Implement emissions calculations.
- Validate the individual modules.

Deliverables:
- Initial energy model.
- Initial economic model.
- Environmental inputs.
- Working model interfaces.

### PHASE 6 — Dependency Engine

Objectives:
- Implement dependency registry.
- Create relationship graph.
- Define model input/output contracts.
- Implement dependency traversal.
- Implement time delays.
- Implement feedback loops where supported.
- Add constraint checks.

Deliverables:
- Dependency engine.
- Dependency visualization.
- Validated cross-system connections.

### PHASE 7 — Alternative Reality Engine

Objectives:
- Implement scenario creation.
- Implement baseline selection.
- Implement interventions.
- Implement isolated scenario state.
- Implement asynchronous simulation execution.
- Implement simulation checkpoints.
- Implement result storage.

Deliverables:
- Scenario manager.
- Simulation orchestrator.
- Intervention interface.
- Simulation execution service.

### PHASE 8 — Results and Analytics

Objectives:
- Implement baseline comparison.
- Implement alternative-world visualization.
- Implement impact timeline.
- Implement geographic impact visualization.
- Implement uncertainty representation.
- Implement dependency-chain explanations.
- Implement scenario export.

Deliverables:
- Scenario results dashboard.
- Comparison engine.
- Timeline visualization.
- Research reports.

### PHASE 9 — Validation and Reliability

Objectives:
- Historical backtesting.
- Model calibration.
- Sensitivity analysis.
- Reproducibility testing.
- Data quality testing.
- Performance testing.
- Security testing.

Deliverables:
- Validation reports.
- Model performance dashboard.
- Reliability reports.
- Documented model limitations.

### PHASE 10 — Global Expansion

Objectives:
- Add remaining world layers.
- Expand geographic coverage.
- Add more datasets.
- Introduce additional domain models.
- Increase infrastructure inventories.
- Integrate more advanced scientific models.
- Optimize distributed computation.

Deliverables:
- Expanded global data platform.
- Additional world systems.
- Advanced hybrid simulation.
- Global alternative-reality environment.

## 6.3 Recommended Initial Repository Structure

```text
WORLDOS/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   │   ├── world-explorer/
│   │   ├── world-intelligence/
│   │   ├── entity-registry/
│   │   ├── simulation-lab/
│   │   ├── scenarios/
│   │   └── timeline/
│   ├── hooks/
│   ├── services/
│   ├── stores/
│   ├── types/
│   └── public/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── middleware/
│   │   └── main.py
│   │
│   ├── migrations/
│   └── tests/
│
├── simulation/
│   ├── core/
│   ├── orchestrator/
│   ├── interfaces/
│   ├── models/
│   │   ├── energy/
│   │   ├── economy/
│   │   ├── environment/
│   │   ├── infrastructure/
│   │   └── population/
│   ├── dependencies/
│   ├── scenarios/
│   ├── validation/
│   └── tests/
│
├── data/
│   ├── ingestion/
│   ├── normalization/
│   ├── validation/
│   ├── catalog/
│   └── schemas/
│
├── infrastructure/
│   ├── docker/
│   ├── database/
│   ├── monitoring/
│   └── deployment/
│
├── docs/
│   ├── 01-PRD.md
│   ├── 02-TRD.md
│   ├── 03-APP-FLOW.md
│   ├── 04-UI-UX-BRIEF.md
│   ├── 05-BACKEND-SCHEMA.md
│   └── 06-IMPLEMENTATION-PLAN.md
│
├── scripts/
├── tests/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

This structure is an initial proposal and may evolve as the application grows.

## 6.4 Development Milestones

### Milestone 1 — Application foundation
A working application with authentication, navigation and dashboard.

### Milestone 2 — Interactive world
A working globe with geographic navigation and initial world layers.

### Milestone 3 — World data
Entity registry, variables, data sources and historical observations.

### Milestone 4 — Domain models
Working energy, economy and environmental models.

### Milestone 5 — Cross-system connections
Validated dependency relationships between the initial models.

### Milestone 6 — Alternative reality
Users can create scenarios and introduce interventions.

### Milestone 7 — Simulation results
Users can compare the baseline against alternative outcomes.

### Milestone 8 — Research reliability
Historical validation, uncertainty and reproducibility.

## 6.5 Testing Strategy

### Unit testing
- Entity validation.
- Variable calculations.
- Model calculations.
- Dependency rules.
- Scenario interventions.

### Integration testing
- Frontend/backend integration.
- Database integration.
- Data ingestion.
- Model communication.
- Simulation execution.

### Scientific testing
- Conservation constraints.
- Historical backtesting.
- Model calibration.
- Sensitivity analysis.
- Uncertainty propagation.

### User interface testing
- Navigation.
- Search.
- Geographic selection.
- Entity inspection.
- Scenario configuration.
- Results visualization.

### Security testing
- Authentication.
- Authorization.
- API validation.
- Input sanitization.
- Scenario isolation.
- Access to restricted data.

## 6.6 Definition of Done

A feature is not complete simply because the AI coding agent generated its code.

A feature is complete when:

1. Requirements are implemented.
2. Code follows project conventions.
3. Data contracts are defined.
4. Unit tests pass.
5. Integration tests pass where applicable.
6. Error states are handled.
7. Security requirements are met.
8. Documentation is updated.
9. No fabricated data is presented as real.
10. The feature works in the integrated application.

---

# FINAL SECTION — MASTER AI CODING AGENT INSTRUCTIONS

## 7.1 Role

You are the principal software architect, senior full-stack engineer, data engineer and simulation systems engineer responsible for implementing WORLDOS.

You must understand all six project documents before writing implementation code.

You are not building a generic dashboard or a simple 3D globe.

You are building the foundation of a modular global digital twin and alternative-reality simulation platform.

## 7.2 Mandatory Development Rules

1. Read all six documents before implementation.
2. Understand the complete WORLDOS vision.
3. Preserve the twelve world layers.
4. Follow the defined entity and variable architecture.
5. Maintain separation between frontend, backend, data and simulation.
6. Do not hardcode temporary data into production services.
7. Do not invent global statistics.
8. Do not present estimates as observations.
9. Do not present AI-generated explanations as validated simulation results.
10. Keep scenarios isolated from the baseline.
11. Version all simulation models.
12. Record data provenance.
13. Handle uncertainty.
14. Use modular architecture.
15. Implement automated tests.
16. Document architectural decisions.
17. Never claim that an unimplemented feature is complete.
18. Never build a fake simulation interface that only changes displayed numbers.
19. Never introduce unnecessary technologies without architectural justification.
20. Do not attempt to implement all twelve world systems before establishing the core architecture.

## 7.3 AI Agent Working Method

Before starting each major feature:

1. Read the relevant project requirements.
2. Inspect the existing repository.
3. Identify dependencies.
4. Create a technical implementation plan.
5. Define the expected data contracts.
6. Identify affected modules.
7. Implement the feature.
8. Write tests.
9. Run tests.
10. Document changes.

Do not rewrite existing working modules unnecessarily.

Do not make unrelated changes when implementing a feature.

When a requirement is ambiguous, identify the ambiguity and present the engineering assumption before making a significant architectural decision.

## 7.4 Source of Truth

The project documentation and approved architecture decisions are the primary requirements sources.

Use the following hierarchy:

1. Approved project requirements.
2. Approved technical architecture.
3. Database and API contracts.
4. Existing tested implementation.
5. Engineering proposals approved during development.

Do not silently change the intended product scope.

## 7.5 First Task for the AI Coding Agent

Do not immediately generate the complete application.

Start with:

**TASK 01 — WORLDOS Architecture and Repository Foundation**

Deliver:

- Repository structure.
- Frontend project initialization.
- Backend project initialization.
- Database configuration.
- Docker development environment.
- Environment variable templates.
- Initial database migrations.
- API health endpoint.
- Frontend/backend connectivity.
- Logging configuration.
- Automated test configuration.
- Initial architecture documentation.

After successful completion, inspect and test the foundation.

Then proceed to:

**TASK 02 — WORLD Ontology and Entity Registry**

Implement:
- Twelve world layers.
- Entity type definitions.
- Physical variable definitions.
- Standard entity schemas.
- Data status classifications.
- Geographic region schema.
- Entity registry APIs.

Continue in the approved implementation order.

## 7.6 Expected Final Product

The long-term WORLDOS product should allow a user to:

1. Open an interactive digital representation of Earth.
2. Explore its physical and human systems.
3. Inspect individual entities and aggregated populations.
4. Understand the relationships between world systems.
5. Access observed and estimated global data.
6. Create an alternative version of the world.
7. Change a policy, physical condition or system variable.
8. Execute the relevant computational models.
9. Observe potential cascading effects.
10. Compare alternative outcomes with the baseline.
11. Examine uncertainty and assumptions.
12. Save, reproduce and share experiments.

The system should grow from validated, interconnected regional models into a broader global simulation platform.

---

# FINAL PROJECT PRINCIPLE

WORLDOS is not intended to reproduce every object, person, process or physical phenomenon on Earth with equal precision.

It is intended to create the most scientifically traceable and interconnected computational representation that available data, validated models and computational resources can support.

**MODEL WHAT CAN BE MEASURED.**

**ESTIMATE WHAT CAN BE INFERRED.**

**SIMULATE WHAT CAN BE EXPLAINED.**

**CONNECT WHAT CAN BE VALIDATED.**

**IDENTIFY WHAT REMAINS UNKNOWN.**

WORLDOS — A GLOBAL DIGITAL TWIN AND INTERACTIVE ALTERNATIVE-REALITY SIMULATION ENGINE.
