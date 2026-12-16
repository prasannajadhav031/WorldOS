"""Ontology seed definitions (WORLDOS.md §1.6 layers, §5.4 ontology).

Seeds *definitions* only — the twelve world layers, their standard entity
types, and core physical variables — plus the single ``global``/Earth root
region (§5.6). It deliberately seeds **no world entities and no observations**:
registry records are created through the API with real provenance (§5.16),
never invented here (§7.2.7).

Idempotent: safe to run on every startup; existing rows are left untouched.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ingestion.catalogue import CATALOGUE
from app.models.data import DataSource
from app.models.simulation import ModelParameter, ModelVersion, SimulationModel
from app.models.ontology import EntityType, PhysicalVariable, WorldLayer
from app.models.registry import GeographicRegion

logger = get_logger(__name__)

# (layer_code, layer_name) — §1.6, in order.
LAYERS: list[tuple[str, str]] = [
    ("01_space_and_orbital_environment", "Space and Orbital Environment"),
    ("02_atmosphere_and_air_composition", "Atmosphere and Air Composition"),
    ("03_oceans_water_and_hydrology", "Oceans, Water and Hydrology"),
    ("04_land_geology_and_natural_resources", "Land, Geology and Natural Resources"),
    ("05_biosphere_and_ecological_systems", "Biosphere and Ecological Systems"),
    ("06_human_population_and_society", "Human Population and Society"),
    ("07_buildings_cities_and_physical_infrastructure", "Buildings, Cities and Physical Infrastructure"),
    ("08_technology_and_electronic_devices", "Technology and Electronic Devices"),
    ("09_energy_and_electricity_systems", "Energy and Electricity Systems"),
    ("10_manufacturing_industry_and_supply_chains", "Manufacturing, Industry and Supply Chains"),
    ("11_global_economy_and_finance", "Global Economy and Finance"),
    ("12_government_institutions_and_geopolitics", "Government, Institutions and Geopolitics"),
]

# layer_code -> [(type_code, type_name), ...] standard entity types (§5.4).
ENTITY_TYPES: dict[str, list[tuple[str, str]]] = {
    "01_space_and_orbital_environment": [
        ("satellite", "Satellite"),
        ("space_station", "Space Station"),
        ("orbital_payload", "Orbital Payload"),
    ],
    "02_atmosphere_and_air_composition": [
        ("weather_station", "Weather Station"),
        ("air_quality_monitoring_station", "Air Quality Monitoring Station"),
        ("radiosonde_station", "Radiosonde Station"),
    ],
    "03_oceans_water_and_hydrology": [
        ("river", "River"),
        ("lake", "Lake"),
        ("reservoir", "Reservoir"),
        ("aquifer", "Aquifer"),
    ],
    "04_land_geology_and_natural_resources": [
        ("mine_site", "Mine Site"),
        ("mineral_deposit", "Mineral Deposit"),
        ("hydrocarbon_field", "Hydrocarbon Field"),
    ],
    "05_biosphere_and_ecological_systems": [
        ("protected_area", "Protected Area"),
        ("forest_ecosystem", "Forest Ecosystem"),
        ("wildlife_population", "Wildlife Population"),
    ],
    "06_human_population_and_society": [
        ("national_population", "National Population (aggregate)"),
        ("subnational_population", "Subnational Population (aggregate)"),
        ("city_population", "City Population (aggregate)"),
    ],
    "07_buildings_cities_and_physical_infrastructure": [
        ("building", "Building"),
        ("bridge", "Bridge"),
        ("road_segment", "Road Segment"),
        ("water_treatment_plant", "Water Treatment Plant"),
    ],
    "08_technology_and_electronic_devices": [
        ("data_center", "Data Center"),
        ("cell_tower", "Cell Tower"),
        ("internet_exchange_point", "Internet Exchange Point"),
    ],
    "09_energy_and_electricity_systems": [
        ("power_plant", "Power Plant"),
        ("electricity_substation", "Electricity Substation"),
        ("transmission_line", "Transmission Line"),
        ("renewable_energy_site", "Renewable Energy Site"),
    ],
    "10_manufacturing_industry_and_supply_chains": [
        ("manufacturing_plant", "Manufacturing Plant"),
        ("industrial_facility", "Industrial Facility"),
        ("port_terminal", "Port Terminal"),
        ("logistics_hub", "Logistics Hub"),
    ],
    "11_global_economy_and_finance": [
        ("central_bank", "Central Bank"),
        ("stock_exchange", "Stock Exchange"),
        ("financial_institution", "Financial Institution"),
    ],
    "12_government_institutions_and_geopolitics": [
        ("government_institution", "Government Institution"),
        ("subnational_government", "Subnational Government"),
        ("international_organization", "International Organization"),
    ],
}

# (variable_code, name, unit, data_type, layer_code) — core variables (§5.4).
# Units/data types are definitional metadata only; no values are seeded.
# Layer-09 variables include the §1.8 MVP set.
VARIABLES: list[tuple[str, str, str | None, str, str | None]] = [
    ("orbital_altitude_km", "Orbital Altitude", "km", "float", "01_space_and_orbital_environment"),
    ("orbital_velocity_km_s", "Orbital Velocity", "km/s", "float", "01_space_and_orbital_environment"),
    ("tracked_space_object_count", "Tracked Space Objects", "count", "int", "01_space_and_orbital_environment"),
    ("air_temperature_c", "Air Temperature", "degC", "float", "02_atmosphere_and_air_composition"),
    ("atmospheric_pressure_hpa", "Atmospheric Pressure", "hPa", "float", "02_atmosphere_and_air_composition"),
    ("co2_concentration_ppm", "CO2 Concentration", "ppm", "float", "02_atmosphere_and_air_composition"),
    ("pm25_concentration_ug_m3", "PM2.5 Concentration", "ug/m3", "float", "02_atmosphere_and_air_composition"),
    ("river_discharge_m3_s", "River Discharge", "m3/s", "float", "03_oceans_water_and_hydrology"),
    ("reservoir_storage_volume_million_m3", "Reservoir Storage Volume", "million_m3", "float", "03_oceans_water_and_hydrology"),
    ("ocean_surface_temperature_c", "Ocean Surface Temperature", "degC", "float", "03_oceans_water_and_hydrology"),
    ("groundwater_level_m", "Groundwater Level", "m", "float", "03_oceans_water_and_hydrology"),
    ("mineral_proven_reserves_million_tonnes", "Mineral Proven Reserves", "million_tonnes", "float", "04_land_geology_and_natural_resources"),
    ("land_area_km2", "Land Area", "km2", "float", "04_land_geology_and_natural_resources"),
    ("forest_cover_percent", "Forest Cover", "percent", "float", "05_biosphere_and_ecological_systems"),
    ("species_population_count", "Species Population", "count", "int", "05_biosphere_and_ecological_systems"),
    ("population_count", "Population", "persons", "int", "06_human_population_and_society"),
    ("population_density_per_km2", "Population Density", "persons/km2", "float", "06_human_population_and_society"),
    ("urban_population_percent", "Urban Population Share", "percent", "float", "06_human_population_and_society"),
    ("building_count", "Building Count", "count", "int", "07_buildings_cities_and_physical_infrastructure"),
    ("road_network_length_km", "Road Network Length", "km", "float", "07_buildings_cities_and_physical_infrastructure"),
    ("internet_users_percent", "Internet Users Share", "percent", "float", "08_technology_and_electronic_devices"),
    ("mobile_subscriptions_per_100_people", "Mobile Subscriptions", "per_100_people", "float", "08_technology_and_electronic_devices"),
    ("data_center_capacity_mw", "Data Center Capacity", "MW", "float", "08_technology_and_electronic_devices"),
    ("electricity_generation_gwh", "Electricity Generation", "GWh", "float", "09_energy_and_electricity_systems"),
    ("electricity_demand_gwh", "Electricity Demand", "GWh", "float", "09_energy_and_electricity_systems"),
    ("industrial_electricity_consumption_gwh", "Industrial Electricity Consumption", "GWh", "float", "09_energy_and_electricity_systems"),
    ("household_electricity_consumption_gwh", "Household Electricity Consumption", "GWh", "float", "09_energy_and_electricity_systems"),
    ("electricity_price_per_kwh", "Electricity Price", "currency_per_kwh", "float", "09_energy_and_electricity_systems"),
    ("energy_emissions_million_tonnes_co2e", "Energy Emissions", "million_tonnes_co2e", "float", "09_energy_and_electricity_systems"),
    ("industrial_output_index", "Industrial Output Index", "index", "float", "10_manufacturing_industry_and_supply_chains"),
    ("freight_volume_million_tonnes", "Freight Volume", "million_tonnes", "float", "10_manufacturing_industry_and_supply_chains"),
    ("gdp_billion_usd", "GDP", "billion_usd", "float", "11_global_economy_and_finance"),
    ("inflation_percent", "Inflation", "percent", "float", "11_global_economy_and_finance"),
    ("unemployment_percent", "Unemployment", "percent", "float", "11_global_economy_and_finance"),
    ("government_energy_tax_rate_percent", "Government Energy Tax Rate", "percent", "float", "12_government_institutions_and_geopolitics"),
    ("fossil_fuel_subsidy_billion_usd", "Fossil Fuel Subsidy", "billion_usd", "float", "12_government_institutions_and_geopolitics"),
]


# Phase 5 model registry seed (§5.10). Parameter defaults mirror the pure
# compute defaults in simulation/models/* — the DB values are what the
# backend actually executes with; both are uncalibrated v1 assumptions.
MODEL_SEED: list[dict] = [
    {
        "model_code": "electricity_demand_model",
        "model_name": "Electricity Demand (GDP-Population Elasticity)",
        "model_category": "energy_demand",
        "domain": "energy",
        "description": "Annual electricity demand from GDP and population elasticities around a base year proxied by observed generation.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/energy/demand.py",
        "formulation": "demand(t) = demand(base) * (GDP(t)/GDP(base))^gdp_elasticity * (POP(t)/POP(base))^population_elasticity; sector splits by fixed shares.",
        "assumptions": [
            "Baseline demand proxied by observed generation in the base year; losses/trade ignored.",
            "Elasticities and sector shares are uncalibrated v1 assumptions pending Phase 9 calibration.",
        ],
        "input_schema": {"variables": ["electricity_generation_gwh", "gdp_billion_usd", "population_count"]},
        "output_schema": {"variables": ["electricity_demand_gwh", "industrial_electricity_consumption_gwh", "household_electricity_consumption_gwh"]},
        "known_limitations": "Annual national scale only; no price, weather, or appliance-saturation effects.",
        "parameters": [
            ("gdp_elasticity", 0.8, "dimensionless", "GDP elasticity of electricity demand"),
            ("population_elasticity", 0.5, "dimensionless", "Population elasticity of electricity demand"),
            ("industrial_share", 0.42, "share", "Industrial share of total demand (assumption)"),
            ("household_share", 0.33, "share", "Household share of total demand (assumption)"),
        ],
    },
    {
        "model_code": "electricity_supply_model",
        "model_name": "Electricity Supply Trend",
        "model_category": "energy_supply",
        "domain": "energy",
        "description": "Generation supply projected by compounding base-year generation at a fixed growth rate, with optional adequacy ratio vs demand.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/energy/supply.py",
        "formulation": "supply(t) = generation(base) * (1 + annual_growth_rate)^(t-base)",
        "assumptions": [
            "Constant growth rate (uncalibrated v1 assumption); no capacity, fuel-mix, or outage modelling.",
        ],
        "input_schema": {"variables": ["electricity_generation_gwh", "electricity_demand_gwh (optional)"]},
        "output_schema": {"variables": ["electricity_generation_gwh", "supply_demand_ratio (optional)"]},
        "known_limitations": "Trend extrapolation only; not a capacity-expansion or dispatch model.",
        "parameters": [
            ("annual_growth_rate", 0.04, "1/year", "Assumed annual generation growth rate"),
            ("reserve_margin", 0.10, "share", "Reserve margin recorded for adequacy checks"),
        ],
    },
    {
        "model_code": "electricity_emissions_model",
        "model_name": "Electricity Emissions (Grid Factor)",
        "model_category": "environment_emissions",
        "domain": "environment",
        "description": "Electricity-sector CO2 from generation times a grid-average emission factor.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/environment/emissions.py",
        "formulation": "emissions_mt(t) = generation_gwh(t) * emission_factor_t_per_gwh / 1e6",
        "assumptions": [
            "Single grid-average emission factor (uncalibrated v1 assumption).",
            "Electricity-sector CO2 only; not total national emissions.",
        ],
        "input_schema": {"variables": ["electricity_generation_gwh"]},
        "output_schema": {"variables": ["energy_emissions_million_tonnes_co2e"]},
        "known_limitations": "No fuel-mix, efficiency, or non-CO2 pollutant modelling; no observed comparator ingested yet.",
        "parameters": [
            ("emission_factor_t_per_gwh", 700.0, "tCO2/GWh", "Grid-average emission factor (assumption)"),
        ],
    },
    {
        "model_code": "electricity_economic_impact_model",
        "model_name": "Electricity Price / Economic Impact",
        "model_category": "economic_impact",
        "domain": "economy",
        "description": "Elasticity chain from an electricity price change to demand and implied GDP; historical mode inverts generation changes into implied GDP for validation.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/economy/impact.py",
        "formulation": "demand_change% = price_elasticity * price_change%; implied GDP(t) = GDP(base) * (demand(t)/demand(base))^(1/gdp_electricity_elasticity)",
        "assumptions": [
            "Elasticities are uncalibrated v1 assumptions, consistent with the demand model.",
            "Single national price shock; no fiscal, sectoral, or behavioural feedbacks.",
        ],
        "input_schema": {"variables": ["electricity_generation_gwh", "gdp_billion_usd"]},
        "output_schema": {"variables": ["electricity_demand_gwh", "gdp_billion_usd"]},
        "known_limitations": "Reduced-form elasticity arithmetic, not a macroeconomic model; outputs are SIMULATED diagnostics only.",
        "parameters": [
            ("price_elasticity_of_demand", -0.3, "dimensionless", "Demand response to electricity price changes"),
            ("gdp_electricity_elasticity", 0.8, "dimensionless", "GDP elasticity consistent with the demand model"),
        ],
    },
    {
        "model_code": "population_projection_model",
        "model_name": "Population Trend Projection",
        "model_category": "demographic_projection",
        "domain": "population",
        "description": "Exponential national population trend; growth from the registered parameter or recent-window CAGR.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/population/projection.py",
        "formulation": "population(t) = population(base) * (1+growth)^(t-base); growth=0 means recent-window CAGR",
        "assumptions": [
            "No fertility/mortality/migration components (Phase 10 trend model).",
        ],
        "input_schema": {"variables": ["population_count"]},
        "output_schema": {"variables": ["population_count"]},
        "known_limitations": "Trend extrapolation only; not a cohort-component demographic model.",
        "parameters": [
            ("growth_rate", 0.0, "1/year", "0 = derive from recent-window CAGR of the input series"),
        ],
    },
    {
        "model_code": "gdp_projection_model",
        "model_name": "GDP Trend Projection",
        "model_category": "economic_trend",
        "domain": "economy",
        "description": "Exponential GDP trend baseline; growth from the registered parameter or recent-window CAGR.",
        "version_number": "1.0.0",
        "code_reference": "simulation/models/economy/gdp.py",
        "formulation": "gdp(t) = gdp(base) * (1+growth)^(t-base); growth=0 means recent-window CAGR",
        "assumptions": [
            "Trend baseline only; no sectoral/fiscal/shock modeling.",
        ],
        "input_schema": {"variables": ["gdp_billion_usd"]},
        "output_schema": {"variables": ["gdp_billion_usd"]},
        "known_limitations": "Simple trend extrapolation, not a macroeconomic forecast model.",
        "parameters": [
            ("growth_rate", 0.0, "1/year", "0 = derive from recent-window CAGR of the input series"),
        ],
    },
]


def _seed_model_registry(db: Session) -> None:
    for spec in MODEL_SEED:
        model = db.scalar(
            select(SimulationModel).where(SimulationModel.model_code == spec["model_code"])
        )
        if model is None:
            model = SimulationModel(
                model_code=spec["model_code"],
                model_name=spec["model_name"],
                model_category=spec["model_category"],
                description=spec["description"],
                domain=spec["domain"],
                owner="WORLDOS",
                status="active",
            )
            db.add(model)
            db.flush()
        version = db.scalar(
            select(ModelVersion).where(
                ModelVersion.model_id == model.id,
                ModelVersion.version_number == spec["version_number"],
            )
        )
        if version is None:
            version = ModelVersion(
                model_id=model.id,
                version_number=spec["version_number"],
                code_reference=spec["code_reference"],
                formulation=spec["formulation"],
                assumptions=spec["assumptions"],
                input_schema=spec["input_schema"],
                output_schema=spec["output_schema"],
                calibration_metadata={"status": "uncalibrated-v1"},
                validation_metrics={"status": "uncalibrated"},
                supported_resolution="annual",
                known_limitations=spec["known_limitations"],
            )
            db.add(version)
            db.flush()
            for name, value, unit, description in spec["parameters"]:
                db.add(
                    ModelParameter(
                        model_version_id=version.id,
                        parameter_name=name,
                        default_value=value,
                        unit=unit,
                        description=description,
                    )
                )


# Phase 6 dependency seed (§5.9): (source, target, relationship_type,
# direction, elasticity, delay_years, confidence, model_code, rule,
# evidence, validation_status). Elasticities mirror Phase 5 model
# parameters; most are assumed_v1 until Phase 9 calibration.
DEPENDENCY_SEED: list[tuple] = [
    ("gdp_billion_usd", "electricity_demand_gwh", "drives", "positive", 0.8, 1, 0.5, "electricity_demand_model", "demand_change% = gdp_change% * gdp_elasticity", "Phase 5 demand model parameter (uncalibrated)", "assumed_v1"),
    ("population_count", "electricity_demand_gwh", "drives", "positive", 0.5, 1, 0.5, "electricity_demand_model", "demand_change% = population_change% * population_elasticity", "Phase 5 demand model parameter (uncalibrated)", "assumed_v1"),
    ("electricity_demand_gwh", "industrial_electricity_consumption_gwh", "comprises", "positive", 1.0, 0, 0.6, "electricity_demand_model", "industrial_change% = total_change% (0.42 share scales levels, not %)", "Phase 5 demand model sector-share assumption", "assumed_v1"),
    ("electricity_demand_gwh", "household_electricity_consumption_gwh", "comprises", "positive", 1.0, 0, 0.6, "electricity_demand_model", "household_change% = total_change% (0.33 share scales levels, not %)", "Phase 5 demand model sector-share assumption", "assumed_v1"),
    ("electricity_demand_gwh", "electricity_generation_gwh", "supplies", "positive", 1.0, 2, 0.4, "electricity_supply_model", "generation responds to demand change with a 2-year lag (assumption)", "Phase 5 supply model linkage assumption", "assumed_v1"),
    ("electricity_generation_gwh", "energy_emissions_million_tonnes_co2e", "emits", "positive", 1.0, 0, 0.9, "electricity_emissions_model", "emissions_mt = generation_gwh * emission_factor / 1e6 (model identity at fixed factor)", "Phase 5 emissions model identity", "structural"),
    ("electricity_generation_gwh", "gdp_billion_usd", "enables", "positive", 1.25, 1, 0.3, "electricity_economic_impact_model", "implied_gdp_change% ~= generation_change% / gdp_electricity_elasticity", "Inverse of demand-model GDP elasticity (Phase 5 impact model)", "assumed_v1"),
    ("electricity_price_per_kwh", "electricity_demand_gwh", "influences", "negative", 0.3, 0, 0.5, "electricity_economic_impact_model", "demand_change% = price_elasticity * price_change% (elasticity stored as magnitude, direction negative)", "Phase 5 economic impact model parameter (uncalibrated)", "assumed_v1"),
    ("government_energy_tax_rate_percent", "electricity_price_per_kwh", "influences", "positive", 0.5, 1, 0.3, None, "price_change% = tax_change% * pass_through (assumption)", "§1.8 reference-experiment pass-through assumption (uncalibrated)", "assumed_v1"),
    ("electricity_generation_gwh", "electricity_price_per_kwh", "influences", "negative", 0.2, 1, 0.3, None, "price_change% = -0.2 * generation_change% (market assumption)", "Supply-price market assumption (uncalibrated)", "assumed_v1"),
]


def _seed_dependencies(db: Session) -> None:
    from app.models.registry import Dependency

    variables = {
        v.variable_code: v
        for v in db.scalars(select(PhysicalVariable)).all()
    }
    models = {
        m.model_code: m
        for m in db.scalars(select(SimulationModel)).all()
    }
    for (
        source_code,
        target_code,
        rel_type,
        direction,
        elasticity,
        delay,
        confidence,
        model_code,
        rule,
        evidence,
        validation_status,
    ) in DEPENDENCY_SEED:
        source = variables.get(source_code)
        target = variables.get(target_code)
        if source is None or target is None:
            continue
        exists = db.scalar(
            select(Dependency).where(
                Dependency.source_variable_id == source.id,
                Dependency.target_variable_id == target.id,
                Dependency.relationship_type == rel_type,
            )
        )
        if exists is None:
            db.add(
                Dependency(
                    source_variable_id=source.id,
                    target_variable_id=target.id,
                    relationship_type=rel_type,
                    influence_direction=direction,
                    model_id=models[model_code].id if model_code and model_code in models else None,
                    mathematical_rule=rule,
                    parameter_definition={"elasticity": elasticity},
                    time_delay_years=delay,
                    geographic_scope="IN (national)",
                    confidence_level=confidence,
                    evidence_reference=evidence,
                    validation_status=validation_status,
                )
            )


def seed_ontology(db: Session) -> None:
    layers_by_code: dict[str, WorldLayer] = {}
    for layer_code, layer_name in LAYERS:
        layer = db.scalar(select(WorldLayer).where(WorldLayer.layer_code == layer_code))
        if layer is None:
            layer = WorldLayer(layer_code=layer_code, layer_name=layer_name)
            db.add(layer)
            db.flush()
        layers_by_code[layer_code] = layer

    for layer_code, entity_types in ENTITY_TYPES.items():
        layer = layers_by_code[layer_code]
        for type_code, type_name in entity_types:
            exists = db.scalar(
                select(EntityType).where(
                    EntityType.layer_id == layer.id,
                    EntityType.type_code == type_code,
                )
            )
            if exists is None:
                db.add(
                    EntityType(
                        layer_id=layer.id,
                        type_code=type_code,
                        type_name=type_name,
                    )
                )

    for variable_code, name, unit, data_type, layer_code in VARIABLES:
        exists = db.scalar(
            select(PhysicalVariable).where(
                PhysicalVariable.variable_code == variable_code
            )
        )
        if exists is None:
            db.add(
                PhysicalVariable(
                    variable_code=variable_code,
                    name=name,
                    unit=unit,
                    data_type=data_type,
                    layer_id=layers_by_code[layer_code].id if layer_code else None,
                )
            )

    global_region = db.scalar(
        select(GeographicRegion).where(GeographicRegion.region_code == "global")
    )
    if global_region is None:
        global_region = GeographicRegion(
            region_code="global",
            region_name="Earth",
            region_type="global",
        )
        db.add(global_region)
        db.flush()

    # India national region: the §1.8 MVP geographic scope. A container only —
    # no values are attached to it by seeding.
    india_region = db.scalar(
        select(GeographicRegion).where(GeographicRegion.region_code == "IN")
    )
    if india_region is None:
        db.add(
            GeographicRegion(
                region_code="IN",
                region_name="India",
                region_type="national",
                parent_region_id=global_region.id,
                country_code="IN",
            )
        )

    # Phase 10 geographic expansion: additional national regions (containers
    # only; observations arrive via catalogue ingestion per country).
    for region_code, region_name, country_code in [
        ("US", "United States", "USA"),
        ("CN", "China", "CHN"),
        ("BR", "Brazil", "BRA"),
        ("DE", "Germany", "DEU"),
        ("JP", "Japan", "JPN"),
    ]:
        exists_region = db.scalar(
            select(GeographicRegion).where(GeographicRegion.region_code == region_code)
        )
        if exists_region is None:
            db.add(
                GeographicRegion(
                    region_code=region_code,
                    region_name=region_name,
                    region_type="national",
                    parent_region_id=global_region.id,
                    country_code=country_code,
                )
            )

    # Dataset catalogue sources (Phase 4): registry definitions with licence
    # metadata only — no observations exist until an ingestion run (§1.8).
    for entry in CATALOGUE.values():
        exists = db.scalar(
            select(DataSource).where(
                DataSource.provider_name == entry.provider_name,
                DataSource.dataset_name == entry.dataset_name,
                DataSource.geographic_coverage == entry.geographic_coverage,
            )
        )
        if exists is None:
            db.add(
                DataSource(
                    provider_name=entry.provider_name,
                    dataset_name=entry.dataset_name,
                    description=entry.description,
                    source_url=entry.source_url,
                    licence=entry.licence,
                    commercial_usage_allowed=entry.commercial_usage_allowed,
                    attribution_required=entry.attribution_required,
                    update_frequency=entry.update_frequency,
                    geographic_coverage=entry.geographic_coverage,
                    temporal_coverage=entry.temporal_coverage,
                    format=entry.format,
                )
            )

    _seed_model_registry(db)
    _seed_dependencies(db)

    db.commit()
    logger.info(
        "ontology seed ensured",
        extra={
            "layers": len(LAYERS),
            "entity_types": sum(len(v) for v in ENTITY_TYPES.values()),
            "variables": len(VARIABLES),
        },
    )
