"""API key authentication for the management API.

Clients send the key in the `X-API-Key` header. Public endpoints (the /r/{code}
redirect, health probes, the web UI) don't use this dependency.
"""

import secrets

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import get_settings

# auto_error=False so we can return our own 401 (instead of FastAPI's 403).
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header)) -> None:
    expected = get_settings().api_key
    if not expected:
        return  # auth disabled (development only — enforced at startup)
    # compare_digest avoids leaking how many characters matched via timing.
    if key is None or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "API-Key"},
        )
