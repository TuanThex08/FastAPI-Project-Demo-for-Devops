"""Per-client rate limiting (slowapi).

Limits are read from settings on every request, so they can be tuned via env
vars without code changes.

Note: the client is identified by `request.client.host`. Behind a reverse
proxy that is the proxy's IP unless uvicorn runs with `--proxy-headers`.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

_settings = get_settings()

limiter = Limiter(
    key_func=get_remote_address,
    enabled=_settings.rate_limit_enabled,
    storage_uri=_settings.rate_limit_storage_uri,
)


def create_limit() -> str:
    return get_settings().rate_limit_create


def redirect_limit() -> str:
    return get_settings().rate_limit_redirect
