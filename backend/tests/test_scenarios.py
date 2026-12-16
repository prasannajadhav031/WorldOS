import uuid

import pytest
from sqlalchemy import func, select

import app.services.scenario_service as scenario_service
from app.ingestion.catalogue import CATALOGUE
from app.models.data import Observation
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


def _variable_id(api_client, code):
    variables = api_client.get("/api/v1/variables").json()
    return next(v["id"] for v in variables if v["variable_code"] == code)


def _create_scenario(api_client, **overrides):
    payload = {
        "scenario_name": f"Tax cut scenario {uuid.uuid4().hex[:6]}",
        "geographic_scope": "IN",
        "simulation_duration_years": 5,
    }
    payload.update(overrides)
    return api_client.post("/api/v1/scenarios", json=payload)


def test_scenario_crud_and_region_validation(api_client):
    created = _create_scenario(api_client)
    assert created.status_code == 201
    body = created.json()
    assert body["simulation_status"] == "draft"
    assert body["simulation_duration"] == 5

    fetched = api_client.get(f"/api/v1/scenarios/{body['id']}")
    assert fetched.status_code == 200

    unknown_region = _create_scenario(api_client, geographic_scope="XX")
    assert unknown_region.status_code == 422

    patched = api_client.patch(
        f"/api/v1/scenarios/{body['id']}", json={"scenario_name": "Renamed scenario"}
    )
    assert patched.status_code == 200
    assert patched.json()["scenario_name"] == "Renamed scenario"

    assert api_client.get(f"/api/v1/scenarios/{uuid.uuid4()}").status_code == 404


def test_intervention_validation(api_client):
    scenario = _create_scenario(api_client).json()
    tax_id = _variable_id(api_client, "government_energy_tax_rate_percent")

    missing_value = api_client.post(
        f"/api/v1/scenarios/{scenario['id']}/interventions",
        json={
            "target_variable_id": tax_id,
            "intervention_type": "percent_change",
        },
    )
    assert missing_value.status_code == 422

    unknown_var = api_client.post(
        f"/api/v1/scenarios/{scenario['id']}/interventions",
        json={
            "target_variable_id": str(uuid.uuid4()),
            "intervention_type": "percent_change",
            "change_percentage": -10.0,
        },
    )
    assert unknown_var.status_code == 422

    created = api_client.post(
        f"/api/v1/scenarios/{scenario['id']}/interventions",
        json={
            "target_variable_id": tax_id,
            "intervention_type": "percent_change",
            "change_percentage": -20.0,
            "effective_start": "2025",
            "assumptions": "test fixture",
        },
    )
    assert created.status_code == 201
    assert created.json()["target_variable_code"] == "government_energy_tax_rate_percent"


def test_scenario_run_end_to_end_and_isolation(api_client, db_session_factory, monkeypatch):
    _seed_series(db_session_factory)
    monkeypatch.setattr(scenario_service, "SessionLocal", db_session_factory)

    with db_session_factory() as db:
        observations_before = db.scalar(select(func.count()).select_from(Observation))

    scenario = _create_scenario(api_client).json()
    api_client.post(
        f"/api/v1/scenarios/{scenario['id']}/interventions",
        json={
            "target_variable_id": _variable_id(
                api_client, "government_energy_tax_rate_percent"
            ),
            "intervention_type": "percent_change",
            "change_percentage": -20.0,
            "effective_start": "2025",
        },
    )

    run_response = api_client.post(f"/api/v1/scenarios/{scenario['id']}/run")
    assert run_response.status_code == 202
    assert run_response.json()["status"] == "queued"

    status = api_client.get(f"/api/v1/scenarios/{scenario['id']}/status").json()
    assert status["scenario_status"] == "completed"
    assert status["latest_run"]["status"] == "completed"
    assert status["latest_run"]["checkpoint_reference"]

    results = api_client.get(f"/api/v1/scenarios/{scenario['id']}/results").json()
    assert results
    assert all(r["quality_status"] == "SIMULATED" for r in results)

    with db_session_factory() as db:
        observations_after = db.scalar(select(func.count()).select_from(Observation))
    assert observations_after == observations_before

    compare = api_client.get(f"/api/v1/scenarios/{scenario['id']}/compare").json()
    demand = next(v for v in compare["variables"] if v["variable_code"] == "electricity_demand_gwh")
    y2028 = next(p for p in demand["years"] if p["year"] == 2028)
    assert y2028["simulated"] > y2028["baseline"]
    assert y2028["percent_diff"] > 0


def test_run_without_baseline_data_fails_cleanly(api_client, db_session_factory):
    scenario = _create_scenario(
        api_client, geographic_scope="global", simulation_duration_years=1
    ).json()
    with db_session_factory() as db:
        from app.repositories import scenarios as scenario_repo

        stored = scenario_repo.get_scenario(db, uuid.UUID(scenario["id"]))
        run = scenario_service.queue_run(db, stored)
        with pytest.raises(Exception):
            scenario_service.execute_run(db, stored, run)
        db.refresh(run)
        assert run.execution_status == "failed"
        assert run.error_message
