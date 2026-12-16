"""Source connectors: fetch + normalize external series into observations.

Connectors only transform published values (with explicit unit conversions
recorded per observation); they never invent or interpolate data. Rows with
missing values are skipped and reported to the ingestion service, which
records them in the job/quality counts (§5.16.11: missing is not zero).
Fetch functions are injectable for tests.
"""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

FetchJson = Callable[[str], object]
FetchText = Callable[[str], str]


class ConnectorError(Exception):
    """Raised when a connector cannot fetch/parse its source at all."""


@dataclass(frozen=True)
class NormalizedObservation:
    variable_code: str
    value: float
    observed_at: datetime
    unit: str
    external_id: str
    temporal_resolution: str = "annual"


def default_fetch_json(url: str) -> object:
    response = httpx.get(url, timeout=120, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def default_fetch_text(url: str) -> str:
    response = httpx.get(url, timeout=120, follow_redirects=True)
    response.raise_for_status()
    return response.text


def annual_datetime(year: int) -> datetime:
    """Annual series are timestamped at the start of their period (UTC)."""
    return datetime(year, 1, 1, tzinfo=timezone.utc)


# --- World Bank WDI -------------------------------------------------------

# World Bank indicator id -> (seeded variable_code, scale to variable unit, unit)
WORLD_BANK_INDICATORS: dict[str, tuple[str, float, str]] = {
    "SP.POP.TOTL": ("population_count", 1.0, "persons"),
    "NY.GDP.MKTP.CD": ("gdp_billion_usd", 1e-9, "billion_usd"),  # USD -> billion USD
    "FP.CPI.TOTL.ZG": ("inflation_percent", 1.0, "percent"),
    "SL.UEM.TOTL.ZS": ("unemployment_percent", 1.0, "percent"),
    "AG.LND.FRST.ZS": ("forest_cover_percent", 1.0, "percent"),
    "EN.ATM.PM25.MC.M3": ("pm25_concentration_ug_m3", 1.0, "ug/m3"),
    "SP.URB.TOTL.IN.ZS": ("urban_population_percent", 1.0, "percent"),
    "EN.POP.DNST": ("population_density_per_km2", 1.0, "persons/km2"),
    # EN.ATM.CO2E.KT (total CO2) and EG.FIN.RNEW.ZS (renewable electricity
    # output %) are not valid on the current World Bank API (verified live,
    # Phase 4: "indicator was not found / deleted or archived") — unmapped.
}

WORLD_BANK_API_BASE = "https://api.worldbank.org/v2"


def fetch_world_bank_series(
    fetch_json: FetchJson,
    indicator_id: str,
    country: str = "IND",
) -> list[NormalizedObservation]:
    variable_code, scale, unit = WORLD_BANK_INDICATORS[indicator_id]
    url = (
        f"{WORLD_BANK_API_BASE}/country/{country}/indicator/{indicator_id}"
        "?format=json&per_page=1000"
    )
    try:
        payload = fetch_json(url)
    except Exception as exc:
        raise ConnectorError(f"World Bank fetch failed for {indicator_id}: {exc}") from exc

    if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
        raise ConnectorError(f"World Bank returned no data for {indicator_id}: {payload!r:.200}")
    meta = payload[0]
    if isinstance(meta, dict) and meta.get("message"):
        raise ConnectorError(f"World Bank error for {indicator_id}: {meta['message']}")

    observations: list[NormalizedObservation] = []
    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        value = row.get("value")
        date = row.get("date")
        if value is None or date is None:
            continue  # missing values are skipped, never zero-filled (§5.16.11)
        try:
            year = int(str(date)[:4])
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        observations.append(
            NormalizedObservation(
                variable_code=variable_code,
                value=numeric * scale,
                observed_at=annual_datetime(year),
                unit=unit,
                external_id=f"WB:{indicator_id}:{country}:{year}",
            )
        )
    return observations


# --- OWID / Ember electricity generation -----------------------------------

OWID_ELECTRICITY_CSV_URL = "https://ourworldindata.org/grapher/electricity-generation.csv"


def fetch_owid_electricity_series(
    fetch_text: FetchText,
    country_code: str = "IND",
) -> list[NormalizedObservation]:
    try:
        text = fetch_text(OWID_ELECTRICITY_CSV_URL)
    except Exception as exc:
        raise ConnectorError(f"OWID/Ember fetch failed: {exc}") from exc

    observations: list[NormalizedObservation] = []
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or "Total electricity" not in reader.fieldnames:
        raise ConnectorError(f"OWID CSV missing expected column: {reader.fieldnames}")
    for row in reader:
        if (row.get("Code") or "").strip() != country_code:
            continue
        raw = (row.get("Total electricity") or "").strip()
        year_raw = (row.get("Year") or "").strip()
        if not raw or not year_raw:
            continue
        try:
            year = int(float(year_raw))
            twh = float(raw)
        except ValueError:
            continue
        observations.append(
            NormalizedObservation(
                variable_code="electricity_generation_gwh",
                value=twh * 1000.0,  # TWh -> GWh (source unit per OWID metadata)
                observed_at=annual_datetime(year),
                unit="GWh",
                external_id=f"OWID-EMBER:ELECTRICITY_GENERATION:{country_code}:{year}",
            )
        )
    if not observations:
        raise ConnectorError(f"OWID CSV contained no rows for {country_code}")
    return observations
