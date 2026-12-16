import uuid

import app.services.scenario_service as scenario_service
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


def _variable_id(api_client, code):
    variables = api_client.get("/api/v1/variables").json()
    return next(v["id"] for v in variables if v["variable_code"] == code)


def _completed_scenario(api_client, db_session_factory, monkeypatch, *, intervention=True):
    _seed_series(db_session_factory)
    monkeypatch.setattr(scenario_service, "SessionLocal", db_session_factory)
    scenario = api_client.post(
        "/api/v1/scenarios",
        json={
            "scenario_name": f"Phase8 scenario {uuid.uuid4().hex[:6]}",
            "geographic_scope": "IN",
            "simulation_duration_years": 5,
        },
    ).json()
    if intervention:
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
    run = api_client.post(f"/api/v1/scenarios/{scenario['id']}/run")
    assert run.status_code == 202
    status = api_client.get(f"/api/v1/scenarios/{scenario['id']}/status").json()
    assert status["scenario_status"] == "completed"
    return scenario


def test_timeline_events_and_variables(api_client, db_session_factory, monkeypatch):
    scenario = _completed_scenario(api_client, db_session_factory, monkeypatch)

    timeline = api_client.get(f"/api/v1/scenarios/{scenario['id']}/timeline").json()

    kinds = {e["kind"] for e in timeline["events"]}
    assert {"intervention", "first_deviation", "peak_deviation", "run_completed"} <= kinds
    intervention_event = next(e for e in timeline["events"] if e["kind"] == "intervention")
    assert intervention_event["year"] == 2025
    demand = next(v for v in timeline["variables"] if v["variable_code"] == "electricity_demand_gwh")
    assert demand["first_deviation_year"] == 2026
    assert demand["peak_percent_diff"] > 0
    # Unaffected variables must not clutter the timeline with +0.00% peaks.
    assert not any(
        e["kind"] == "peak_deviation" and e["variable_code"] == "population_count"
        for e in timeline["events"]
    )


def test_geo_impact_single_region_honesty(api_client, db_session_factory, monkeypatch):
    scenario = _completed_scenario(api_client, db_session_factory, monkeypatch)

    geo = api_client.get(f"/api/v1/scenarios/{scenario['id']}/geo-impact").json()

    assert geo["region_code"] == "IN"
    assert geo["simulated_region_only"] is True
    assert any(v["variable_code"] == "electricity_demand_gwh" for v in geo["impacted_variables"])
    india = next(r for r in geo["regions"] if r["region_code"] == "IN")
    assert india["is_scenario_region"] is True


def test_explanation_chains_for_demand(api_client, db_session_factory, monkeypatch):
    scenario = _completed_scenario(api_client, db_session_factory, monkeypatch)

    body = api_client.get(
        f"/api/v1/scenarios/{scenario['id']}/explanation",
        params={"variable_code": "electricity_demand_gwh"},
    ).json()

    assert body["chains"]
    paths = [tuple(c["path"]) for c in body["chains"]]
    assert any(
        "government_energy_tax_rate_percent" in path
        and "electricity_price_per_kwh" in path
        and path[-1] == "electricity_demand_gwh"
        for path in paths
    )
    assert body["assumptions"]


def test_uncertainty_band(api_client, db_session_factory, monkeypatch):
    scenario = _completed_scenario(api_client, db_session_factory, monkeypatch)

    body = api_client.post(
        f"/api/v1/scenarios/{scenario['id']}/uncertainty",
        json={"variable_code": "electricity_demand_gwh"},
    ).json()

    assert body["band"]
    assert all(p["minimum"] <= p["median"] <= p["maximum"] for p in body["band"])
    labels = {r["label"] for r in body["runs"]}
    assert "base" in labels
    assert "confidence interval" in body["note"]


def test_export_json_csv_and_report(api_client, db_session_factory, monkeypatch):
    scenario = _completed_scenario(api_client, db_session_factory, monkeypatch)

    exported = api_client.get(
        f"/api/v1/scenarios/{scenario['id']}/export", params={"format": "json"}
    ).json()
    assert exported["scenario"]["id"] == scenario["id"]
    assert exported["compare"] is not None
    assert "SIMULATED" in exported["disclaimer"]

    csv_response = api_client.get(
        f"/api/v1/scenarios/{scenario['id']}/export", params={"format": "csv"}
    )
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert "electricity_demand_gwh" in csv_response.text
    assert "SIMULATED" in csv_response.text

    report = api_client.get(f"/api/v1/scenarios/{scenario['id']}/report").text
    assert scenario["scenario_name"] in report
    assert "SIMULATED" in report
    assert "World Bank" in report  # provenance section (catalogue sources)


def test_stored_comparison_round_trip(api_client, db_session_factory, monkeypatch):
    baseline = _completed_scenario(
        api_client, db_session_factory, monkeypatch, intervention=False
    )
    alternative = _completed_scenario(api_client, db_session_factory, monkeypatch)

    created = api_client.post(
        f"/api/v1/scenarios/{alternative['id']}/comparisons",
        json={"baseline_scenario_id": baseline["id"]},
    )
    assert created.status_code == 201
    assert created.json()["baseline_scenario_id"] == baseline["id"]

    listed = api_client.get(
        f"/api/v1/scenarios/{alternative['id']}/comparisons"
    ).json()
    assert len(listed) == 1
    assert "electricity_demand_gwh" in listed[0]["comparison_metadata"]["variable_codes"]
