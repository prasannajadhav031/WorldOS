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

    # Dataset catalogue sources (Phase 4): registry definitions with licence
    # metadata only — no observations exist until an ingestion run (§1.8).
    for entry in CATALOGUE.values():
        exists = db.scalar(
            select(DataSource).where(
                DataSource.provider_name == entry.provider_name,
                DataSource.dataset_name == entry.dataset_name,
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

    db.commit()
    logger.info(
        "ontology seed ensured",
        extra={
            "layers": len(LAYERS),
            "entity_types": sum(len(v) for v in ENTITY_TYPES.values()),
            "variables": len(VARIABLES),
        },
    )
