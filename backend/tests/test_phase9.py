import uuid

from app.ingestion.catalogue import CATALOGUE
from app.repositories import data as data_repo
from app.services.ingestion_service import run_ingestion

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
                "country": {"id": "IN", "value": "India"},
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


def _seed_series(db_session_factory):
    with db_session_factory() as db:
        for code, kwargs in [
            ("world_bank_wdi_in", {"fetch_json": _wb_fake_fetch}),
            ("owid_ember_electricity_in", {"fetch_text": _owid_fake_fetch}),
        ]:
            entry = CATALOGUE[code]
            source = data_repo.get_data_source_by_provider_dataset(
                db, entry.provider_name, entry.dataset_name
            )
            assert source is not None
            run_ingestion(db, source, entry, **kwargs)


def _model_id(api_client, code):
    models = api_client.get("/api/v1/models").json()
    return next(m["id"] for m in models if m["model_code"] == code)


def test_holdout_backtest(api_client, db_session_factory):
    _seed_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_demand_model")

    response = api_client.post(
        f"/api/v1/models/{model_id}/backtest",
        json={"region_code": "IN", "holdout_start_year": 2022},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["holdout_start_year"] == 2022
    assert body["holdout_metrics"]["observations_compared"] == 2  # 2023, 2024
    assert [c["year"] for c in body["comparisons"]] == [2023, 2024]
    assert body["in_sample_metrics"]["observations_compared"] == len(YEARS)


def test_backtest_rejects_holdout_beyond_data(api_client, db_session_factory):
    _seed_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_supply_model")
    response = api_client.post(
        f"/api/v1/models/{model_id}/backtest",
        json={"region_code": "IN", "holdout_start_year": 2099},
    )
    assert response.status_code == 422


def test_calibration_mints_new_version(api_client, db_session_factory):
    _seed_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_demand_model")

    response = api_client.post(
        f"/api/v1/models/{model_id}/calibrate", json={"region_code": "IN"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["new_version_number"].startswith("1.0.0-cal")
    assert body["mape_after_percent"] <= body["mape_before_percent"] + 1e-9
    assert body["parameters"]

    versions = api_client.get(f"/api/v1/models/{model_id}/versions").json()
    numbers = {v["version_number"] for v in versions}
    assert body["new_version_number"] in numbers
    calibrated = next(v for v in versions if v["version_number"] == body["new_version_number"])
    assert calibrated["calibration_metadata"]["method"]


def test_calibrate_emissions_without_comparator_422(api_client, db_session_factory):
    _seed_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_emissions_model")
    response = api_client.post(
        f"/api/v1/models/{model_id}/calibrate", json={"region_code": "IN"}
    )
    assert response.status_code == 422


def test_sensitivity_and_reproducibility(api_client, db_session_factory):
    _seed_series(db_session_factory)
    model_id = _model_id(api_client, "electricity_demand_model")

    sensitivity = api_client.post(
        f"/api/v1/models/{model_id}/sensitivity", json={"region_code": "IN"}
    ).json()
    assert sensitivity["rows"]
    deltas = [abs(r["delta_percent"]) for r in sensitivity["rows"]]
    assert deltas == sorted(deltas, reverse=True)
    assert sensitivity["base_value_at_horizon"] is not None

    reproducibility = api_client.post(
        f"/api/v1/models/{model_id}/reproducibility", json={"region_code": "IN"}
    ).json()
    assert reproducibility["deterministic"] is True
    assert reproducibility["input_hash"]


def test_data_quality_report(api_client, db_session_factory):
    _seed_series(db_session_factory)
    report = api_client.get("/api/v1/validation/data-quality").json()
    names = {c["name"] for c in report["checks"]}
    assert "observations_without_unit" in names
    assert "duplicate_observation_identities" in names
    assert "dependencies_assumed_v1" in names
    assert report["overall_status"] in {"pass", "warn", "fail"}


def test_performance_report(api_client, db_session_factory):
    _seed_series(db_session_factory)
    report = api_client.get("/api/v1/validation/performance").json()
    names = {op["name"] for op in report["operations"]}
    assert "world_overview_counts" in names
    assert all(op["median_ms"] >= 0 for op in report["operations"])


def test_security_report_surfaces_auth_gap(api_client):
    report = api_client.get("/api/v1/validation/security").json()
    by_name = {c["name"]: c for c in report["checks"]}
    assert by_name["authentication_authorization"]["status"] == "fail"
    assert by_name["observation_immutability"]["status"] == "pass"
    assert report["overall_status"] == "fail"
    assert by_name["cors_origins"]["status"] == "pass"
