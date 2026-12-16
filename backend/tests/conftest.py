import os

# Tests seed their own isolated DB; never let app lifespan seed the dev DB.
os.environ.setdefault("WORLDOS_SEED_ON_STARTUP", "false")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401 - registers all tables on Base.metadata
from app.db.base import Base
from app.db.seed import seed_ontology
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client() -> TestClient:
    """Plain client (health/root tests; no DB access)."""
    return TestClient(app)


@pytest.fixture(scope="module")
def db_session_factory(tmp_path_factory):
    """Isolated SQLite DB with the TASK 02 ontology seeded once per module."""
    db_path = tmp_path_factory.mktemp("worldos-test") / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with factory() as db:
        seed_ontology(db)
    yield factory
    engine.dispose()


@pytest.fixture()
def api_client(db_session_factory) -> TestClient:
    """Client with get_db overridden to the isolated test database."""

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
