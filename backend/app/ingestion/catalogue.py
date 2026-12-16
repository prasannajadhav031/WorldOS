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

Phase 10 expands the same verified sources to additional countries
(USA/CHN/BRA/DEU/JPN for WDI; USA/CHN for Ember electricity generation).
India/CEA sources remain absent: licence and machine-readable access were
not verified to the same standard (docs/datasets.md).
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
    country_code: str  # ISO3-ish code used by the source API (IND/USA/CHN...)
    value_status: DataStatus
    accuracy_label: str
    processing_method: str


def _wb_entry(region_name: str, region_code: str, country_code: str) -> CatalogueEntry:
    return CatalogueEntry(
        code=f"world_bank_wdi_{region_code.lower()}",
        provider_name="World Bank",
        dataset_name="World Development Indicators",
        description=(
            "World Development Indicators annual series for "
            f"{region_name} ({country_code}): population, GDP, inflation, "
            "unemployment, forest area, PM2.5 exposure, urban population "
            "share, population density, fetched from the World Bank API v2. "
            "Values are World Bank compiled estimates and are stored with "
            "status ESTIMATED."
        ),
        source_url="https://data.worldbank.org/",
        licence="CC BY 4.0 (attribution: The World Bank: World Development Indicators: Data source)",
        commercial_usage_allowed=True,
        attribution_required=True,
        update_frequency="annual",
        geographic_coverage=f"{region_name} ({country_code})",
        temporal_coverage="annual, series-dependent (API)",
        format="API (JSON)",
        connector="world_bank",
        region_code=region_code,
        country_code=country_code,
        value_status=DataStatus.ESTIMATED,
        accuracy_label="World Bank compiled estimates (WDI)",
        processing_method="world-bank-wdi-connector-v1",
    )


def _owid_entry(region_name: str, region_code: str, country_code: str) -> CatalogueEntry:
    return CatalogueEntry(
        code=f"owid_ember_electricity_{region_code.lower()}",
        provider_name="Our World in Data / Ember",
        dataset_name="Electricity generation (Ember via OWID Grapher)",
        description=(
            f"Annual total electricity generation for {region_name} from "
            "Ember Yearly Electricity Data via the Our World in Data "
            "Grapher CSV. Source unit is terawatt-hours; stored as "
            "gigawatt-hours (x1000) in the seeded "
            "electricity_generation_gwh variable. Values compiled by Ember "
            "from official/national sources are stored as OBSERVED."
        ),
        source_url="https://ourworldindata.org/grapher/electricity-generation",
        licence="CC BY 4.0 (Ember; OWID processing CC BY — cite: Ember (2026) with major processing by Our World in Data)",
        commercial_usage_allowed=True,
        attribution_required=True,
        update_frequency="annual",
        geographic_coverage=f"{region_name} ({country_code})",
        temporal_coverage="annual (Grapher CSV)",
        format="CSV (Grapher)",
        connector="owid_ember",
        region_code=region_code,
        country_code=country_code,
        value_status=DataStatus.OBSERVED,
        accuracy_label="Ember compiled from official sources (via OWID)",
        processing_method="owid-ember-connector-v1",
    )


CATALOGUE: dict[str, CatalogueEntry] = {
    entry.code: entry
    for entry in [
        _wb_entry("India", "IN", "IND"),
        _wb_entry("the United States", "US", "USA"),
        _wb_entry("China", "CN", "CHN"),
        _wb_entry("Brazil", "BR", "BRA"),
        _wb_entry("Germany", "DE", "DEU"),
        _wb_entry("Japan", "JP", "JPN"),
        _owid_entry("India", "IN", "IND"),
        _owid_entry("the United States", "US", "USA"),
        _owid_entry("China", "CN", "CHN"),
    ]
}


def find_entry_for_source(
    provider_name: str, dataset_name: str, geographic_coverage: str | None = None
) -> CatalogueEntry | None:
    for entry in CATALOGUE.values():
        if entry.provider_name != provider_name or entry.dataset_name != dataset_name:
            continue
        if geographic_coverage is not None and entry.geographic_coverage != geographic_coverage:
            continue
        return entry
    return None
