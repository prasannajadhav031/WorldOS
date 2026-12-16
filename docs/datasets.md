# WORLDOS Dataset Catalogue (Phase 4)

Licence terms below were verified against the publishers' own pages on
2026-12-16. Only sources at this standard are registered as catalogue
entries in `backend/app/ingestion/catalogue.py` and seeded into the
`data_sources` registry. Attribution must travel with the data (§5.8,
CC BY terms): the World Intelligence UI shows provider, dataset, and
licence on every indicator/series.

## Registered sources

### 1. World Bank — World Development Indicators (WDI)

- **Access:** World Bank API v2, no key — `GET /v2/country/IND/indicator/{CODE}?format=json&per_page=1000` (`backend/app/ingestion/connectors.py`).
- **Licence:** CC BY 4.0 — "Unless indicated otherwise… free to copy, distribute, adapt… for commercial or noncommercial purposes", attribution format *The World Bank: Dataset name: Data source*. https://data.worldbank.org/summary-terms-of-use (commercial use allowed, attribution required).
- **Status assigned:** `ESTIMATED` (WDI values are compiled estimates, not direct observations).
- **Mappings** (annual, region `IN`, observed_at = Jan 1 of the data year):

  | WB indicator | WORLDOS variable | Conversion |
  |---|---|---|
  | `SP.POP.TOTL` | `population_count` | ×1 (persons) |
  | `NY.GDP.MKTP.CD` | `gdp_billion_usd` | USD ×1e-9 → billion USD |
  | `FP.CPI.TOTL.ZG` | `inflation_percent` | ×1 |
  | `SL.UEM.TOTL.ZS` | `unemployment_percent` | ×1 |
  | `AG.LND.FRST.ZS` | `forest_cover_percent` | ×1 |
  | `EN.ATM.PM25.MC.M3` | `pm25_concentration_ug_m3` | ×1 |

- **Verified unavailable on the current API (live check, do not map):**
  `EN.ATM.CO2E.KT` → "The indicator was not found. It may have been deleted
  or archived"; `EG.FIN.RNEW.ZS` → "The provided parameter value is not
  valid". Both were attempted during Phase 4 bring-up and removed.

### 2. Ember Yearly Electricity Data via Our World in Data (OWID Grapher)

- **Access:** `https://ourworldindata.org/grapher/electricity-generation.csv` (full CSV; connector filters `Code=IND`).
- **Licence:** Ember content CC BY 4.0 (https://ember-energy.org/creative-commons/); OWID-produced data CC BY, third-party data under original provider terms — cite *"Ember (2026) – with major processing by Our World in Data"* (OWID ETL snapshot metadata records the Ember licence as CC BY 4.0). Commercial use allowed, attribution required.
- **Status assigned:** `OBSERVED` (Ember compiles from official/national energy statistics — reliable reports per §5.13; the processing is recorded in observation metadata).
- **Mapping:** `Total electricity` (TWh per OWID metadata) ×1000 → `electricity_generation_gwh` (GWh), annual, region `IN`.

### Phase 10 expansion (same licences, more coverage)

- WDI catalogue generalized to **IN, US, CN, BR, DE, JP** (regions seeded as
  containers; per-country ingestion via the same connector with the country
  parameter). Two mappings added: `SP.URB.TOTL.IN.ZS` →
  `urban_population_percent`, `EN.POP.DNST` → `population_density_per_km2`
  (both verified live). Live US ingestion: 431 observations, 8 indicators.
- Ember electricity generation generalized to **US and CN** in addition
  to India (same Grapher CSV, country filter per entry).
- Attempted and rejected: OWID electricity-CO₂ Grapher slugs
  (`co2-emissions-from-electricity`, `electricity-co2-emissions`, etc. all
  404 on 2026-12-16 — no verified series, not registered).

## Ingestion behaviour (all sources)

`POST /data-sources/{id}/ingest` runs the entry's connector synchronously
(backend `app/services/ingestion_service.py`): creates an ingestion job
(running → completed/failed), skips null/missing source values (never
zero-filled, §5.16.11), skips already-recorded observations as duplicates
(idempotent re-runs), writes a quality report (completeness over assessed
rows — duplicates are not "missing" — freshness from latest observation),
and stamps `last_ingested_at`. Total connector failure records a failed
job + quality report and returns HTTP 502; partial per-series failures
complete with rejections itemised in the quality report.

## Deferred candidates (not registered, not ingested)

- **CEA / India national electricity statistics** (monthly generation, fuel
  supply, prices): the natural source for §1.8 fuel-supply and price
  variables, but publication is PDF/XLS-report based and licence terms for
  bulk reuse were not verified to the standard above. Deferred until a
  machine-readable source + licence are confirmed; do not scrape-and-assume.
- **Taxes/subsidies, weather inputs, household/industrial split**: no
  verified machine-readable CC/open source selected yet. The seeded
  variables for these (§1.8) remain defined-but-unpopulated — by design,
  not by omission in the UI (empty states say so).
- **Ember electricity-sector CO₂**: sector-specific (not total energy
  emissions); would need its own variable definition before any mapping.
