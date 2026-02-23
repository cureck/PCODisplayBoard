"""Display Groups API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.database import DisplayGroupModel
from app.models.schemas import DisplayGroup, DisplayGroupCreate, DisplayGroupUpdate

router = APIRouter()


@router.get("", response_model=List[DisplayGroup])
async def list_display_groups(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all display groups"""
    groups = db.query(DisplayGroupModel).order_by(
        DisplayGroupModel.display_order
    ).offset(skip).limit(limit).all()

    return groups


@router.post("", response_model=DisplayGroup, status_code=status.HTTP_201_CREATED)
async def create_display_group(
    group: DisplayGroupCreate,
    db: Session = Depends(get_db)
):
    """Create a new display group"""
    db_group = DisplayGroupModel(**group.dict())
    db.add(db_group)
    db.commit()
    db.refresh(db_group)
    return db_group


@router.patch("/{group_id}", response_model=DisplayGroup)
async def update_display_group(
    group_id: str,
    group_update: DisplayGroupUpdate,
    db: Session = Depends(get_db)
):
    """Update a display group"""
    db_group = db.query(DisplayGroupModel).filter(
        DisplayGroupModel.id == group_id
    ).first()

    if not db_group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Display group not found"
        )

    # Update fields
    update_data = group_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_group, field, value)

    db.commit()
    db.refresh(db_group)
    return db_group


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_display_group(
    group_id: str,
    db: Session = Depends(get_db)
):
    """Delete a display group"""
    db_group = db.query(DisplayGroupModel).filter(
        DisplayGroupModel.id == group_id
    ).first()

    if not db_group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Display group not found"
        )

    db.delete(db_group)
    db.commit()
    return None
