"""Pydantic schemas (request/response models)."""

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.validators import is_safe_public_url


class ItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["Widget"])
    description: str | None = Field(default=None, max_length=1000)
    price: float = Field(default=0.0, ge=0, examples=[9.99])
    is_active: bool = True


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ItemRead(ItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class LinkCreate(BaseModel):
    target_url: HttpUrl = Field(..., examples=["https://www.example.com/a/long/path"])
    custom_code: str | None = Field(
        default=None,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Optional custom alias (letters, digits, _ and -).",
        examples=["my-link"],
    )
    expires_at: datetime | None = Field(
        default=None,
        description="Optional expiry time (UTC). The link stops working after this.",
    )

    @field_validator("target_url")
    @classmethod
    def _url_must_be_public(cls, v: HttpUrl) -> HttpUrl:
        if not is_safe_public_url(str(v)):
            raise ValueError("URL must point to a public http(s) address")
        return v

    @field_validator("expires_at")
    @classmethod
    def _expiry_must_be_future(cls, v: datetime | None) -> datetime | None:
        if v is not None:
            now = datetime.now(UTC)
            # Treat a naive datetime as UTC.
            when = v if v.tzinfo else v.replace(tzinfo=UTC)
            if when <= now:
                raise ValueError("expires_at must be in the future")
        return v


class LinkUpdate(BaseModel):
    is_active: bool | None = None
    expires_at: datetime | None = None


class LinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    target_url: str
    short_url: str
    clicks: int
    is_active: bool
    is_expired: bool
    expires_at: datetime | None
    created_at: datetime


class LinkPage(BaseModel):
    items: list[LinkRead]
    total: int
    skip: int
    limit: int


class HealthStatus(BaseModel):
    status: str = "ok"


class ReadinessStatus(BaseModel):
    status: str
    database: str
