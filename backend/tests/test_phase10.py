import uuid

from sqlalchemy import func, select

import app.services.scenario_service as scenario_service
from app.ingestion.catalogue import CATALOGUE, find_entry_for_source
from app.models.data import DataSource, Observation
from app.repositories import scenarios as scenario_repo
from app.services.ingestion_service import run_ingestion
from app.tasks.celery_app import execute_scenario_task

YEARS = [2020, 2021, 2022, 2023, 2024]


def _wb_fake_fetch(url: str):
    indicator = url.split("/indicator/")[1].split("?")[0]
    base = {
        "SP.POP.TOTL": 1380000000,
        "NY.GDP.MKTP.CD": 2.7e12,
        "FP.CPI.TOTL.ZG": 6.0,
        "SL.UEM.TOTL.ZS": 5.0,
        "AG.LND.FRST.ZS": 24.0,
        "EN.ATM.PM25.MC.M3": 54.0,
        "SP.URB.TOTL.IN.ZS": 35.0,
        "EN.POP.DNST": 470.0,
    }
    return [
        {"page": 1},
        [
            {
                "indicator": {"id": indicator, "value": indicator},
                "country": {"id": "XX", "value": "Testland"},
                "date": str(year),
                "value": base[indicator] * (1.0 + 0.05 * i),
            }
            for i, year in enumerate(YEARS)
        ],
    ]


def _owid_fake_fetch(url: str):
    lines = ["Entity,Code,Year,Total electricity"]
    for year, twh in zip(YEARS, [1500, 1600, 1700, 1850, 1950]):
        lines.append(f"India,IND,{year},{twh}")
    return "\n".join(lines)


def _seed_india_series(db_session_factory):
    with db_session_factory() as db:
        for code, kwargs in [
            ("world_bank_wdi_in", {"fetch_json": _wb_fake_fetch}),
            ("owid_ember_electricity_in", {"fetch_text": _owid_fake_fetch}),
        ]:
            entry = CATALOGUE[code]
            source = db.scalar(
                select(DataSource).where(
                    DataSource.provider_name == entry.provider_name,
                    DataSource.dataset_name == entry.dataset_name,
                    DataSource.geographic_coverage == entry.geographic_coverage,
                )
            )
            assert source is not None, f"catalogue source not seeded: {code}"
            run_ingestion(db, source, entry, **kwargs)


def test_expanded_regions_seeded(api_client):
    regions = api_client.get("/api/v1/world/regions").json()
    codes = {r["region_code"] for r in regions}
    assert {"IN", "US", "CN", "BR", "DE", "JP", "global"} <= codes


def test_catalogue_expanded_with_country_entries():
    wb_codes = [e.code for e in CATALOGUE.values() if e.connector == "world_bank"]
    owid_codes = [e.code for e in CATALOGUE.values() if e.connector == "owid_ember"]
    assert len(wb_codes) == 6  # IN, US, CN, BR, DE, JP
    assert len(owid_codes) == 3  # IN, US, CN
    entry = find_entry_for_source(
        "World Bank", "World Development Indicators", "the United States (USA)"
    )
    assert entry is not None and entry.country_code == "USA" and entry.region_code == "US"


def test_catalogue_sources_seeded_per_country(api_client):
    sources = api_client.get("/api/v1/data-sources").json()
    coverages = {s["geographic_coverage"] for s in sources}
    assert "India (IND)" in coverages
    assert "the United States (USA)" in coverages
    assert "China (CHN)" in coverages
    assert len(sources) >= 9


def test_world_bank_usa_ingestion_uses_country_and_region(api_client, db_session_factory):
    seen_urls: list[str] = []

    def recording_fetch(url: str):
        seen_urls.append(url)
        return _wb_fake_fetch(url)

    entry = CATALOGUE["world_bank_wdi_us"]
    with db_session_factory() as db:
        source = db.scalar(
            select(DataSource).where(
                DataSource.geographic_coverage == entry.geographic_coverage,
                DataSource.provider_name == entry.provider_name,
            )
        )
        assert source is not None
        job = run_ingestion(db, source, entry, fetch_json=recording_fetch)
        assert job.job_status == "completed"
        assert job.records_processed > 0

    assert seen_urls and all("/country/USA/" in url for url in seen_urls)

    regions = api_client.get("/api/v1/world/regions").json()
    us_id = next(r["id"] for r in regions if r["region_code"] == "US")
    indicators = api_client.get(f"/api/v1/analytics/regions/{us_id}").json()
    codes = {i["variable_code"] for i in indicators}
    assert {"population_count", "gdp_billion_usd", "urban_population_percent"} <= codes


def test_new_trend_models_seeded_and_validate(api_client, db_session_factory):
    _seed_india_series(db_session_factory)
    models = api_client.get("/api/v1/models").json()
    codes = {m["model_code"] for m in models}
    assert {"population_projection_model", "gdp_projection_model"} <= codes

    pop_id = next(m["id"] for m in models if m["model_code"] == "population_projection_model")
    response = api_client.post(
        f"/api/v1/models/{pop_id}/validate", json={"region_code": "IN"}
    )
    assert response.status_code == 200
    assert response.json()["metrics"]["observations_compared"] == len(YEARS)


def test_celery_task_executes_run_sync(api_client, db_session_factory, monkeypatch):
    _seed_india_series(db_session_factory)
    monkeypatch.setattr(scenario_service, "SessionLocal", db_session_factory)

    scenario = api_client.post(
        "/api/v1/scenarios",
        json={
            "scenario_name": f"Celery path {uuid.uuid4().hex[:6]}",
            "geographic_scope": "IN",
            "simulation_duration_years": 3,
        },
    ).json()

    with db_session_factory() as db:
        stored = scenario_repo.get_scenario(db, uuid.UUID(scenario["id"]))
        run = scenario_service.queue_run(db, stored)
        run_id = run.id

    # Direct .run() invocation bypasses the broker (same code path as worker).
    execute_scenario_task.run(scenario["id"], str(run_id))

    status = api_client.get(f"/api/v1/scenarios/{scenario['id']}/status").json()
    assert status["latest_run"]["status"] == "completed"
