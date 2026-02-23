"""Display Mode API endpoints"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.models.database import (
    ScheduleModel, DisplayGroupModel, PositionModel, AssignmentModel, ServiceTypeModel,
    AssignmentStatus, PersonStatisticsModel
)
from app.models.schemas import (
    CurrentDisplay, DisplaySchedule, DisplayPositionGroup,
    DisplayPosition, DisplayPositionAssignment
)

router = APIRouter()


@router.get("/current", response_model=CurrentDisplay)
async def get_current_display(db: Session = Depends(get_db)):
    """Get current live roster for display"""

    # Get currently live schedule
    live_schedule = db.query(ScheduleModel).filter(
        ScheduleModel.is_live == True
    ).first()

    if not live_schedule:
        return CurrentDisplay(schedule=None, groups=[])

    # Get service type name
    service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == live_schedule.service_type_id
    ).first()

    # Build schedule info
    display_schedule = DisplaySchedule(
        id=live_schedule.id,
        title=live_schedule.title,
        service_type_name=service_type.name if service_type else "Unknown",
        service_date=live_schedule.service_date,
        is_live=live_schedule.is_live
    )

    # Get all display groups
    display_groups = db.query(DisplayGroupModel).order_by(
        DisplayGroupModel.display_order
    ).all()

    groups_data = []

    for group in display_groups:
        # Get positions in this group
        positions = db.query(PositionModel).filter(
            PositionModel.display_group_id == group.id,
            PositionModel.is_displayed == True
        ).order_by(PositionModel.display_order).all()

        positions_data = []

        for position in positions:
            # Get all assignments for this position in the live schedule (only confirmed)
            # Note: Checking for both enum and string values for compatibility
            assignments = db.query(AssignmentModel).filter(
                AssignmentModel.schedule_id == live_schedule.id,
                AssignmentModel.position_id == position.id
            ).filter(
                (AssignmentModel.status == AssignmentStatus.CONFIRMED) |
                (AssignmentModel.status == "confirmed")
            ).all()

            display_assignments = []
            for assignment in assignments:
                # Get statistics for this person
                acceptance_rate = None
                times_scheduled = None

                if assignment.pco_person_id:
                    # Get overall acceptance rate (across all positions)
                    overall_stats = db.query(PersonStatisticsModel).filter(
                        PersonStatisticsModel.pco_person_id == assignment.pco_person_id,
                        PersonStatisticsModel.position_id.is_(None)
                    ).first()
                    acceptance_rate = overall_stats.acceptance_rate if overall_stats else None

                    # Get position-specific times scheduled
                    position_stats = db.query(PersonStatisticsModel).filter(
                        PersonStatisticsModel.pco_person_id == assignment.pco_person_id,
                        PersonStatisticsModel.position_id == position.id
                    ).first()
                    times_scheduled = position_stats.total_assignments if position_stats else None

                display_assignments.append(DisplayPositionAssignment(
                    person_name=assignment.override_person_name or assignment.person_name,
                    photo_url=assignment.photo_url,
                    status=assignment.status,
                    acceptance_rate=acceptance_rate,
                    times_scheduled=times_scheduled
                ))

            positions_data.append(DisplayPosition(
                id=position.id,
                name=position.name,
                assignments=display_assignments
            ))

        if positions_data:  # Only include groups with positions
            groups_data.append(DisplayPositionGroup(
                id=group.id,
                name=group.name,
                layout=group.layout,
                positions=positions_data
            ))

    return CurrentDisplay(
        schedule=display_schedule,
        groups=groups_data
    )
