"""Pytest fixtures — an in-memory SQLite DB per test, isolated from real data."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from app.ratelimit import limiter

TEST_API_KEY = "test-api-key"


@pytest.fixture(autouse=True)
def test_settings(monkeypatch):
    """Pin settings for tests so a developer's local .env can't change them."""
    settings = get_settings()
    monkeypatch.setattr(settings, "api_key", TEST_API_KEY)
    # Tests build their own in-memory schema; never migrate the real app.db.
    monkeypatch.setattr(settings, "auto_migrate", False)
    limiter.reset()  # rate-limit counters are global; start every test fresh
    yield settings
    limiter.reset()


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory DB for the test
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, headers={"X-API-Key": TEST_API_KEY}) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
