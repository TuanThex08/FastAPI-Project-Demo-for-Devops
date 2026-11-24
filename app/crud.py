"""Database access layer (CRUD operations for items and short links)."""

import secrets
import string

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas

_CODE_ALPHABET = string.ascii_letters + string.digits
# 62^6 ≈ 56 billion codes, so a few attempts is far more than enough.
_MAX_CODE_ATTEMPTS = 5


class CodeAlreadyExists(Exception):
    """Raised when a requested custom short code is already taken."""


def get_item(db: Session, item_id: int) -> models.Item | None:
    return db.get(models.Item, item_id)


def list_items(db: Session, skip: int = 0, limit: int = 100) -> list[models.Item]:
    stmt = select(models.Item).offset(skip).limit(limit).order_by(models.Item.id)
    return list(db.scalars(stmt).all())


def create_item(db: Session, item: schemas.ItemCreate) -> models.Item:
    db_item = models.Item(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


def update_item(
    db: Session, db_item: models.Item, item: schemas.ItemUpdate
) -> models.Item:
    for field, value in item.model_dump(exclude_unset=True).items():
        setattr(db_item, field, value)
    db.commit()
    db.refresh(db_item)
    return db_item


def delete_item(db: Session, db_item: models.Item) -> None:
    db.delete(db_item)
    db.commit()


# --- Short links ---------------------------------------------------------


def _generate_code(length: int = 6) -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def get_link_by_code(db: Session, code: str) -> models.ShortLink | None:
    stmt = select(models.ShortLink).where(models.ShortLink.code == code)
    return db.scalars(stmt).first()


def list_links(db: Session, skip: int = 0, limit: int = 100) -> list[models.ShortLink]:
    stmt = (
        select(models.ShortLink)
        .order_by(models.ShortLink.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def count_links(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(models.ShortLink)) or 0


def create_link(db: Session, link: schemas.LinkCreate) -> models.ShortLink:
    # The UNIQUE index on `code` is the source of truth. Checking "does it
    # exist?" before inserting is racy: two concurrent requests can both see
    # "free" and the second insert fails. So we just insert and handle the
    # IntegrityError: a taken custom code -> 409, a random collision -> retry.
    attempts = 1 if link.custom_code else _MAX_CODE_ATTEMPTS
    for _ in range(attempts):
        db_link = models.ShortLink(
            code=link.custom_code or _generate_code(),
            target_url=str(link.target_url),
            expires_at=link.expires_at,
        )
        db.add(db_link)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        db.refresh(db_link)
        return db_link

    if link.custom_code:
        raise CodeAlreadyExists(link.custom_code)
    raise RuntimeError("Could not generate a unique short code")


def update_link(
    db: Session, db_link: models.ShortLink, data: schemas.LinkUpdate
) -> models.ShortLink:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(db_link, field, value)
    db.commit()
    db.refresh(db_link)
    return db_link


def increment_clicks(db: Session, db_link: models.ShortLink) -> None:
    # Let the database do the arithmetic (`SET clicks = clicks + 1`) so that
    # concurrent redirects can't overwrite each other's increments.
    db.execute(
        update(models.ShortLink)
        .where(models.ShortLink.id == db_link.id)
        .values(clicks=models.ShortLink.clicks + 1)
    )
    db.commit()


def delete_link(db: Session, db_link: models.ShortLink) -> None:
    db.delete(db_link)
    db.commit()
