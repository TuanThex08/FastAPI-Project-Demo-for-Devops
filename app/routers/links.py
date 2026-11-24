"""URL shortener endpoints.

- Management API lives under the versioned prefix (e.g. /api/v1/links).
- The public redirect lives at the root (/r/{code}) so shortened URLs stay short.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.database import get_db
from app.ratelimit import create_limit, limiter, redirect_limit
from app.security import require_api_key

# Management API: requires the API key.
router = APIRouter(
    prefix="/links", tags=["links"], dependencies=[Depends(require_api_key)]
)
# Public redirect: anyone with the short link can use it.
redirect_router = APIRouter(tags=["redirect"])


def _to_read(db_link: models.ShortLink, request: Request) -> schemas.LinkRead:
    short_url = str(request.base_url) + f"r/{db_link.code}"
    return schemas.LinkRead(
        id=db_link.id,
        code=db_link.code,
        target_url=db_link.target_url,
        short_url=short_url,
        clicks=db_link.clicks,
        is_active=db_link.is_active,
        is_expired=db_link.is_expired,
        expires_at=db_link.expires_at,
        created_at=db_link.created_at,
    )


@router.post("", response_model=schemas.LinkRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(create_limit)
def create_link(
    link: schemas.LinkCreate, request: Request, db: Session = Depends(get_db)
) -> schemas.LinkRead:
    try:
        db_link = crud.create_link(db, link)
    except crud.CodeAlreadyExists:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Custom code already in use"
        ) from None
    return _to_read(db_link, request)


@router.get("", response_model=schemas.LinkPage)
def list_links(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> schemas.LinkPage:
    links = crud.list_links(db, skip=skip, limit=limit)
    return schemas.LinkPage(
        items=[_to_read(link, request) for link in links],
        total=crud.count_links(db),
        skip=skip,
        limit=limit,
    )


@router.get("/{code}", response_model=schemas.LinkRead)
def get_link(
    code: str, request: Request, db: Session = Depends(get_db)
) -> schemas.LinkRead:
    db_link = crud.get_link_by_code(db, code)
    if db_link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Link not found")
    return _to_read(db_link, request)


@router.patch("/{code}", response_model=schemas.LinkRead)
def update_link(
    code: str,
    data: schemas.LinkUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> schemas.LinkRead:
    db_link = crud.get_link_by_code(db, code)
    if db_link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Link not found")
    db_link = crud.update_link(db, db_link, data)
    return _to_read(db_link, request)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(code: str, db: Session = Depends(get_db)) -> None:
    db_link = crud.get_link_by_code(db, code)
    if db_link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Link not found")
    crud.delete_link(db, db_link)


@redirect_router.get("/r/{code}")
@limiter.limit(redirect_limit)
def redirect_to_target(
    code: str, request: Request, db: Session = Depends(get_db)
) -> RedirectResponse:
    db_link = crud.get_link_by_code(db, code)
    if db_link is None or not db_link.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Link not found")
    if db_link.is_expired:
        raise HTTPException(status.HTTP_410_GONE, detail="Link has expired")
    crud.increment_clicks(db, db_link)
    return RedirectResponse(
        url=db_link.target_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT
    )
