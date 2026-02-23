"""Positions API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from app.core.database import get_db
from app.models.database import PositionModel, TeamModel
from app.models.schemas import Position, PositionCreate, PositionUpdate

router = APIRouter()


class BulkPositionUpdate(BaseModel):
    """Schema for bulk position updates"""
    position_updates: List[dict]


@router.get("/teams/{team_id}/positions", response_model=List[Position])
async def list_positions_for_team(
    team_id: str,
    db: Session = Depends(get_db)
):
    """List positions for a team"""
    # Verify team exists
    team = db.query(TeamModel).filter(TeamModel.id == team_id).first()

    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    positions = db.query(PositionModel).filter(
        PositionModel.team_id == team_id
    ).order_by(PositionModel.display_order).all()

    return positions


@router.patch("/{position_id}", response_model=Position)
async def update_position(
    position_id: str,
    position_update: PositionUpdate,
    db: Session = Depends(get_db)
):
    """Update a position"""
    db_position = db.query(PositionModel).filter(
        PositionModel.id == position_id
    ).first()

    if not db_position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Position not found"
        )

    # Update fields
    update_data = position_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_position, field, value)

    db.commit()
    db.refresh(db_position)
    return db_position


@router.post("/bulk-update", response_model=List[Position])
async def bulk_update_positions(
    bulk_update: BulkPositionUpdate,
    db: Session = Depends(get_db)
):
    """Update multiple positions at once"""
    updated_positions = []

    for update in bulk_update.position_updates:
        position_id = update.get("id")
        if not position_id:
            continue

        db_position = db.query(PositionModel).filter(
            PositionModel.id == position_id
        ).first()

        if db_position:
            for field, value in update.items():
                if field != "id" and hasattr(db_position, field):
                    setattr(db_position, field, value)
            updated_positions.append(db_position)

    db.commit()
    for position in updated_positions:
        db.refresh(position)

    return updated_positions
