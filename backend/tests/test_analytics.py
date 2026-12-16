import uuid

from app.ingestion.catalogue import CATALOGUE
from app.models.data import DataSource
from app.repositories import data as data_repo
from app.services.ingestion_service import run_ingestion


def _wb_fake_fetch(url: str):
    """Canned World Bank payloads (one 2024 row per indicator)."""
    indicator = url.split("/indicator/")[1].split("?")[0]
    values = {
        "SP.POP.TOTL": 1463865525,
        "NY.GDP.MKTP.CD": 3.5e12,
        "FP.CPI.TOTL.ZG": 5.4,
        "SL.UEM.TOTL.ZS": 3.2,
        "AG.LND.FRST.ZS": 24.0,
        "EN.ATM.CO2E.KT": 3000000,
        "EN.ATM.PM25.MC.M3": 54.4,
        "SP.URB.TOTL.IN.ZS": 35.0,
        "EN.POP.DNST": 470.0,
        "EG.FIN.RNEW.ZS": 12.5,
    }
    return [
        {"page": 1, "pages": 1},
        [
            {
                "indicator": {"id": indicator, "value": indicator},
                "country": {"id": "IN", "value": "India"},
                "date": "2024",
                "value": values[indicator],
            }
        ],
    ]


def _ingest_wb(db_session_factory):
    entry = CATALOGUE["world_bank_wdi_in"]
    with db_session_factory() as db:
        source = data_repo.get_data_source_by_provider_dataset(
            db, entry.provider_name, entry.dataset_name
        )
        if source is None:
            source = data_repo.create_data_source(
                db,
                DataSource(
                    provider_name=entry.provider_name,
                    dataset_name=entry.dataset_name,
                    licence=entry.licence,
                ),
            )
        run_ingestion(db, source, entry, fetch_json=_wb_fake_fetch)
        return source.id


def _region_by_code(api_client, code):
    regions = api_client.get("/api/v1/world/regions").json()
    return next(r for r in regions if r["region_code"] == code)


def test_regional_indicators_carry_status_and_source(api_client, db_session_factory):
    source_id = _ingest_wb(db_session_factory)
    india = _region_by_code(api_client, "IN")

    response = api_client.get(f"/api/v1/analytics/regions/{india['id']}")

    assert response.status_code == 200
    indicators = response.json()
    population = next(i for i in indicators if i["variable_code"] == "population_count")
    assert population["value"] == 1463865525
    assert population["unit"] == "persons"
    assert population["status"] == "ESTIMATED"
    assert population["data_source"]["id"] == str(source_id)
    assert population["data_source"]["dataset_name"] == "World Development Indicators"


def test_global_analytics_empty_without_global_observations(api_client, db_session_factory):
    _ingest_wb(db_session_factory)
    # India observations must never be presented as global values (§2.6).
    assert api_client.get("/api/v1/analytics/global").json() == []


def test_series_chronological_and_404s(api_client, db_session_factory):
    _ingest_wb(db_session_factory)
    india = _region_by_code(api_client, "IN")
    variables = api_client.get("/api/v1/variables").json()
    gdp = next(v for v in variables if v["variable_code"] == "gdp_billion_usd")

    series = api_client.get(
        f"/api/v1/analytics/regions/{india['id']}/variables/{gdp['id']}/series"
    )
    assert series.status_code == 200
    body = series.json()
    assert body["variable_code"] == "gdp_billion_usd"
    assert [p["value"] for p in body["points"]] == [3500.0]
    assert body["points"][0]["status"] == "ESTIMATED"

    assert (
        api_client.get(f"/api/v1/analytics/regions/{uuid.uuid4()}").status_code == 404
    )
    assert (
        api_client.get(
            f"/api/v1/analytics/regions/{india['id']}/variables/{uuid.uuid4()}/series"
        ).status_code
        == 404
    )
