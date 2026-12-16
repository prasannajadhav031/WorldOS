import uuid

import pytest
from sqlalchemy import func, select

from app.ingestion.catalogue import CATALOGUE
from app.ingestion.connectors import WORLD_BANK_INDICATORS, ConnectorError
from app.models.data import DataSource, Observation
from app.repositories import data as data_repo
from app.services.ingestion_service import run_ingestion


def _wb_fake_fetch(url: str):
    """Canned World Bank payloads: one real row + one null row per indicator."""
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
            },
            {
                "indicator": {"id": indicator, "value": indicator},
                "country": {"id": "IN", "value": "India"},
                "date": "2023",
                "value": None,
            },
        ],
    ]


def _owid_fake_fetch(url: str):
    return (
        "Entity,Code,Year,Total electricity\n"
        "India,IND,2023,185.7\n"
        "China,CHN,2023,9200.0\n"
        "India,IND,2024,190.25\n"
        "India,IND,2022,\n"
    )


def _catalogue_source(db, entry_code) -> DataSource:
    entry = CATALOGUE[entry_code]
    existing = data_repo.get_data_source_by_provider_dataset(
        db, entry.provider_name, entry.dataset_name
    )
    if existing is not None:
        return existing
    return data_repo.create_data_source(
        db,
        DataSource(
            provider_name=entry.provider_name,
            dataset_name=entry.dataset_name,
            licence=entry.licence,
        ),
    )


def test_world_bank_ingestion_transforms_and_is_idempotent(db_session_factory):
    entry = CATALOGUE["world_bank_wdi_in"]
    with db_session_factory() as db:
        source = _catalogue_source(db, entry.code)

        job = run_ingestion(db, source, entry, fetch_json=_wb_fake_fetch)

        assert job.job_status == "completed"
        assert job.records_processed == len(WORLD_BANK_INDICATORS)
        assert job.records_rejected == 0

        observations = list(db.scalars(select(Observation)))
        assert len(observations) == len(WORLD_BANK_INDICATORS)
        by_code = {o.variable.variable_code: o for o in observations}
        # Unit conversions applied per catalogue mapping (docs/datasets.md).
        assert by_code["gdp_billion_usd"].value == pytest.approx(3500.0)
        assert by_code["population_count"].value == pytest.approx(1463865525)
        assert all(o.status == "ESTIMATED" for o in observations)
        assert all(o.metadata_record.temporal_resolution == "annual" for o in observations)

        # Re-run: everything already recorded is skipped as duplicate.
        rerun = run_ingestion(db, source, entry, fetch_json=_wb_fake_fetch)
        assert rerun.records_processed == 0
        assert rerun.records_rejected == len(WORLD_BANK_INDICATORS)
        count = db.scalar(select(func.count()).select_from(Observation))
        assert count == len(WORLD_BANK_INDICATORS)


def test_owid_ingestion_converts_twh_to_gwh_and_filters_country(db_session_factory):
    entry = CATALOGUE["owid_ember_electricity_in"]
    with db_session_factory() as db:
        source = _catalogue_source(db, entry.code)

        job = run_ingestion(db, source, entry, fetch_text=_owid_fake_fetch)

        assert job.job_status == "completed"
        assert job.records_processed == 2  # India 2023+2024; China row + blank skipped
        observations = list(db.scalars(select(Observation).where(Observation.data_source_id == source.id)))
        values = sorted(o.value for o in observations)
        assert values == [pytest.approx(185700.0), pytest.approx(190250.0)]
        assert all(o.unit == "GWh" for o in observations)
        assert all(o.status == "OBSERVED" for o in observations)


def test_connector_failure_records_failed_job_and_quality_report(db_session_factory):
    entry = CATALOGUE["world_bank_wdi_in"]
    with db_session_factory() as db:
        source = _catalogue_source(db, entry.code)

        def failing_fetch(url: str):
            raise RuntimeError("network down (test)")

        with pytest.raises(ConnectorError):
            run_ingestion(db, source, entry, fetch_json=failing_fetch)

        jobs = data_repo.list_ingestion_jobs(db, source.id)
        assert jobs and jobs[0].job_status == "failed"
        reports = data_repo.list_quality_reports(db, source.id)
        assert reports and reports[0].completeness_score == 0.0


def test_ingest_endpoint_unknown_source_and_no_connector(api_client):
    missing = api_client.post(f"/api/v1/data-sources/{uuid.uuid4()}/ingest")
    assert missing.status_code == 404

    created = api_client.post(
        "/api/v1/data-sources",
        json={
            "provider_name": f"NoConnector-{uuid.uuid4().hex[:8]}",
            "dataset_name": "not-in-catalogue",
        },
    ).json()
    response = api_client.post(f"/api/v1/data-sources/{created['id']}/ingest")
    assert response.status_code == 422
