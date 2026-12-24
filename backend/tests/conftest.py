"""Shared test setup."""

import os

# Set before the app is imported, because settings are read at import time.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["CHECKER_ENABLED"] = "false"

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import checker
from app.database import Base, SessionLocal
from app.main import app


@pytest.fixture
def database(tmp_path):
    """Give each test its own empty SQLite database file."""
    engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    SessionLocal.configure(bind=engine)
    yield
    engine.dispose()  # Windows cannot delete the file while it is open


@pytest.fixture
def client(database):
    return TestClient(app)


@pytest.fixture
def fake_website(monkeypatch):
    """Replace real HTTP with a fake website. Set status_code to choose its answer."""

    class FakeWebsite:
        status_code = 200

        def answer(self, request: httpx.Request) -> httpx.Response:
            return httpx.Response(self.status_code)

    website = FakeWebsite()
    transport = httpx.MockTransport(website.answer)
    monkeypatch.setattr(checker, "create_client", lambda: httpx.AsyncClient(transport=transport))
    return website
