"""Dataset catalogue (WORLDOS.md §1.8 MVP scope, §5.8 licence recording).

Only sources whose licence was verified against the publisher's own terms
are registered here (see docs/datasets.md for citations and mappings):

- World Bank World Development Indicators — CC BY 4.0, attribution required
  ("The World Bank: World Development Indicators: Data source"),
  https://data.worldbank.org/summary-terms-of-use
- Ember Yearly Electricity Data via Our World in Data Grapher — CC BY 4.0
  (Ember content; OWID processing CC BY), cite
  "Ember (2026) – with major processing by Our World in Data",
  https://ember-energy.org/creative-commons/

India/CEA sources are intentionally absent: licence and machine-readable
access were not verified to the same standard, so they are documented as
deferred candidates in docs/datasets.md rather than seeded.
"""

from dataclasses import dataclass

from app.models.enums import DataStatus


@dataclass(frozen=True)
class CatalogueEntry:
    code: str
    provider_name: str
    dataset_name: str
    description: str
    source_url: str
    licence: str
    commercial_usage_allowed: bool
    attribution_required: bool
    update_frequency: str
    geographic_coverage: str
    temporal_coverage: str
    format: str
    connector: str  # "world_bank" | "owid_ember"
    region_code: str
    value_status: DataStatus
    accuracy_label: str
    processing_method: str


CATALOGUE: dict[str, CatalogueEntry] = {
    "world_bank_wdi_india": CatalogueEntry(
        code="world_bank_wdi_india",
        provider_name="World Bank",
        dataset_name="World Development Indicators",
        description=(
            "World Development Indicators annual series for India (population, "
            "GDP, inflation, unemployment, forest area, PM2.5 exposure), fetched "
            "from the World Bank API v2. Values are World Bank compiled "
            "estimates and are stored with status ESTIMATED."
        ),
        source_url="https://data.worldbank.org/",
        licence="CC BY 4.0 (attribution: The World Bank: World Development Indicators: Data source)",
        commercial_usage_allowed=True,
        attribution_required=True,
        update_frequency="annual",
        geographic_coverage="India (IND)",
        temporal_coverage="annual, series-dependent (API)",
        format="API (JSON)",
        connector="world_bank",
        region_code="IN",
        value_status=DataStatus.ESTIMATED,
        accuracy_label="World Bank compiled estimates (WDI)",
        processing_method="world-bank-wdi-connector-v1",
    ),
    "owid_ember_electricity_india": CatalogueEntry(
        code="owid_ember_electricity_india",
        provider_name="Our World in Data / Ember",
        dataset_name="Electricity generation (Ember via OWID Grapher)",
        description=(
            "Annual total electricity generation for India from Ember Yearly "
            "Electricity Data via the Our World in Data Grapher CSV. Source "
            "unit is terawatt-hours; stored as gigawatt-hours (x1000) in the "
            "seeded electricity_generation_gwh variable. Values compiled by "
            "Ember from official/national sources are stored as OBSERVED."
        ),
        source_url="https://ourworldindata.org/grapher/electricity-generation",
        licence="CC BY 4.0 (Ember; OWID processing CC BY — cite: Ember (2026) with major processing by Our World in Data)",
        commercial_usage_allowed=True,
        attribution_required=True,
        update_frequency="annual",
        geographic_coverage="India (IND)",
        temporal_coverage="annual (Grapher CSV)",
        format="CSV (Grapher)",
        connector="owid_ember",
        region_code="IN",
        value_status=DataStatus.OBSERVED,
        accuracy_label="Ember compiled from official sources (via OWID)",
        processing_method="owid-ember-connector-v1",
    ),
}


def find_entry_for_source(provider_name: str, dataset_name: str) -> CatalogueEntry | None:
    for entry in CATALOGUE.values():
        if entry.provider_name == provider_name and entry.dataset_name == dataset_name:
            return entry
    return None
