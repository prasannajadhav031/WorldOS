import uuid

from sqlalchemy import func, select

from app.ingestion.catalogue import CATALOGUE
from app.models.simulation import SimulationResult, SimulationRun
from app.repositories import data as data_repo
from app.services.ingestion_service import run_ingestion

YEARS = [2020, 2021, 2022, 2023, 2024]


def _wb_fake_fetch(url: str):
    indicator = url.split("/indicator/")[1].split("?")[0]
    base_values = {
        "SP.POP.TOTL": 1380000000,
        "NY.GDP.MKTP.CD": 2.7e12,
        "FP.CPI.TOTL.ZG": 6.0,
        "SL.UEM.TOTL.ZS": 5.0,
        "AG.LND.FRST.ZS": 24.0,
        "EN.ATM.PM25.MC.M3": 54.0,
        "SP.URB.TOTL.IN.ZS": 35.0,
        "EN.POP.DNST": 470.0,
    }
    rows = []
    for i, year in enumerate(YEARS):
        factor = 1.0 + 0.05 * i  # deterministic growth for pop/GDP-relevant series
        rows.append(
            {
                "indicator": {"id": indicator, "value": indicator},
                "country": {"id": "IN", "value": "India"},
                "date": str(year),
                "value": base_values[indicator] * factor,
            }
        )
    return [{"page": 1, "pages": 1}, rows]


def _owid_fake_fetch(url: str):
    lines = ["Entity,Code,Year,Total electricity"]
    for year, twh in zip(YEARS, [1500, 1600, 1700, 1850, 1950]):
        lines.append(f"India,IND,{year},{twh}")
    return "\n".join(lines)


def _seed_live_series(db_session_factory):
    with db_session_factory() as db:
        for code, kwargs in [
            ("world_bank_wdi_in", {"fetch_json": _wb_fake_fetch}),
            ("owid_ember_electricity_in", {"fetch_text": _owid_fake_fetch}),
        ]:
            entry = CATALOGUE[code]
            source = data_repo.get_data_source_by_provider_dataset(
                db, entry.provider_name, entry.dataset_name
            )
            assert source is not None  # seeded by catalogue seed
            run_ingestion(db, source, entry, **kwargs)


def _model_id(api_client, code):
    models = api_client.get("/api/v1/models").json()
    return next(m["id"] for m in models if m["model_code"] == code)


def test_demand_validation_backtests_against_generation(api_client, db_session_factory):
    _seed_live_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_demand_model")

    response = api_client.post(
        f"/api/v1/models/{model_id}/validate", json={"region_code": "IN"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["metrics"]["observations_compared"] == len(YEARS)
    assert body["metrics"]["mape_percent"] >= 0
    assert [c["year"] for c in body["comparisons"]] == YEARS
    assert body["assumptions"]

    with db_session_factory() as db:
        runs = db.scalar(select(func.count()).select_from(SimulationRun))
        results = db.scalar(select(func.count()).select_from(SimulationResult))
        assert runs >= 1
        assert results > 0
        statuses = set(db.scalars(select(SimulationResult.quality_status)))
        assert statuses == {"SIMULATED"}


def test_emissions_validation_without_comparator_is_honest(api_client, db_session_factory):
    _seed_live_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_emissions_model")

    response = api_client.post(
        f"/api/v1/models/{model_id}/validate", json={"region_code": "IN"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["metrics"] is None
    assert any("comparator" in w for w in body["warnings"])


def test_validate_unknown_region_404(api_client, db_session_factory):
    _seed_live_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_supply_model")
    response = api_client.post(
        f"/api/v1/models/{model_id}/validate", json={"region_code": "XX"}
    )
    assert response.status_code == 404
    assert uuid.UUID(model_id)
