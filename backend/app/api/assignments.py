"""Assignments API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from datetime import datetime

from app.core.database import get_db
from app.models.database import AssignmentModel, ScheduleModel, AssignmentStatus, PositionModel, TeamModel
from app.models.schemas import Assignment, AssignmentUpdate

router = APIRouter()


@router.get("/schedules/{schedule_id}/assignments", response_model=List[Assignment])
async def list_assignments_for_schedule(
    schedule_id: str,
    db: Session = Depends(get_db)
):
    """Get all assignments for a schedule"""
    # Verify schedule exists
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.id == schedule_id
    ).first()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Only return confirmed assignments (hide declined/pending from display)
    # Note: Checking for both enum and string values for compatibility
    assignments = db.query(AssignmentModel).filter(
        AssignmentModel.schedule_id == schedule_id
    ).filter(
        (AssignmentModel.status == AssignmentStatus.CONFIRMED) |
        (AssignmentModel.status == "confirmed")
    ).options(
        joinedload(AssignmentModel.position).joinedload(PositionModel.team)
    ).all()

    return assignments


@router.patch("/{assignment_id}", response_model=Assignment)
async def update_assignment(
    assignment_id: str,
    assignment_update: AssignmentUpdate,
    db: Session = Depends(get_db)
):
    """Update an assignment"""
    db_assignment = db.query(AssignmentModel).filter(
        AssignmentModel.id == assignment_id
    ).first()

    if not db_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )

    # Update fields
    update_data = assignment_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_assignment, field, value)

    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@router.post("/{assignment_id}/photo", response_model=Assignment)
async def set_assignment_photo(
    assignment_id: str,
    photo_url: str,
    db: Session = Depends(get_db)
):
    """Manually set a photo for an assignment"""
    db_assignment = db.query(AssignmentModel).filter(
        AssignmentModel.id == assignment_id
    ).first()

    if not db_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )

    db_assignment.photo_url = photo_url
    db_assignment.photo_updated_at = datetime.utcnow()

    db.commit()
    db.refresh(db_assignment)
    return db_assignment
