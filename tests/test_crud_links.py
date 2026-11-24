"""Concurrency-related tests that talk to the CRUD layer directly."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud, models, schemas
from app.database import Base


@pytest.fixture
def session_factory(tmp_path):
    # A file-backed DB so two sessions really are two separate connections.
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine)
    engine.dispose()


def test_increment_clicks_does_not_lose_updates(session_factory):
    s1, s2 = session_factory(), session_factory()
    link = crud.create_link(s1, schemas.LinkCreate(target_url="https://example.com"))

    # Both "requests" have loaded the link while clicks == 0.
    stale = s2.get(models.ShortLink, link.id)
    assert stale.clicks == 0

    crud.increment_clicks(s1, link)
    crud.increment_clicks(s2, stale)  # read-modify-write would write 1 again

    s1.expire_all()
    assert s1.get(models.ShortLink, link.id).clicks == 2
    s1.close()
    s2.close()


def test_random_code_collision_is_retried(session_factory, monkeypatch):
    db = session_factory()
    crud.create_link(
        db, schemas.LinkCreate(target_url="https://example.com", custom_code="taken1")
    )

    # First generated code collides with the existing one, second is free.
    codes = iter(["taken1", "fresh1"])
    monkeypatch.setattr(crud, "_generate_code", lambda: next(codes))

    link = crud.create_link(db, schemas.LinkCreate(target_url="https://example.org"))
    assert link.code == "fresh1"
    db.close()


def test_taken_custom_code_raises(session_factory):
    db = session_factory()
    payload = schemas.LinkCreate(target_url="https://example.com", custom_code="mine")
    crud.create_link(db, payload)
    with pytest.raises(crud.CodeAlreadyExists):
        crud.create_link(db, payload)
    db.close()
