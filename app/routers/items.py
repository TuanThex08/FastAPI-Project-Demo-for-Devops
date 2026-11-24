"""CRUD endpoints for items."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.security import require_api_key

router = APIRouter(
    prefix="/items", tags=["items"], dependencies=[Depends(require_api_key)]
)


@router.get("", response_model=list[schemas.ItemRead])
def list_items(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[schemas.ItemRead]:
    return crud.list_items(db, skip=skip, limit=limit)


@router.post("", response_model=schemas.ItemRead, status_code=status.HTTP_201_CREATED)
def create_item(
    item: schemas.ItemCreate, db: Session = Depends(get_db)
) -> schemas.ItemRead:
    return crud.create_item(db, item)


@router.get("/{item_id}", response_model=schemas.ItemRead)
def get_item(item_id: int, db: Session = Depends(get_db)) -> schemas.ItemRead:
    db_item = crud.get_item(db, item_id)
    if db_item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Item not found")
    return db_item


@router.put("/{item_id}", response_model=schemas.ItemRead)
def update_item(
    item_id: int, item: schemas.ItemUpdate, db: Session = Depends(get_db)
) -> schemas.ItemRead:
    db_item = crud.get_item(db, item_id)
    if db_item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Item not found")
    return crud.update_item(db, db_item, item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Session = Depends(get_db)) -> None:
    db_item = crud.get_item(db, item_id)
    if db_item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Item not found")
    crud.delete_item(db, db_item)
