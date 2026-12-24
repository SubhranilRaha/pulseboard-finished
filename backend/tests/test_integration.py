"""Tests against a real PostgreSQL. Skipped unless TEST_DATABASE_URL is set.

Warning: they delete all PulseBoard tables in that database.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.database import Base, SessionLocal
from app.main import app

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not set"),
]


@pytest.fixture
def postgres_client():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    SessionLocal.configure(bind=engine)
    yield TestClient(app)
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_health_with_postgresql(postgres_client):
    assert postgres_client.get("/api/health").json() == {"status": "ok"}


def test_monitor_life_cycle_with_postgresql(postgres_client, fake_website):
    created = postgres_client.post(
        "/api/monitors", json={"name": "Example", "url": "https://example.com"}
    )
    monitor_id = created.json()["id"]

    check = postgres_client.post(f"/api/monitors/{monitor_id}/check").json()
    assert check["is_up"] is True

    [monitor] = postgres_client.get("/api/monitors").json()
    assert monitor["status"] == "UP"
    assert monitor["uptime_24h"] == 100.0

    # PostgreSQL enforces the foreign key, so this also proves that checks are deleted first.
    assert postgres_client.delete(f"/api/monitors/{monitor_id}").status_code == 204
    assert postgres_client.get("/api/monitors").json() == []
