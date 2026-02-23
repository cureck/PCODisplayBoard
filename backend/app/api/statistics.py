"""Statistics API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta
from dateutil import parser as date_parser
import logging

from app.core.database import get_db
from app.models.database import (
    ServiceTypeModel, ScheduleModel, ScheduleStatus,
    AssignmentModel, AssignmentStatus, TeamModel, PositionModel, PersonStatisticsModel
)
from app.services.pco_service import get_pco_service
from app.services.statistics_service import get_statistics_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/sync-historical", status_code=status.HTTP_202_ACCEPTED)
async def sync_historical_assignments(
    lookback_days: int = 730,  # 2 years default
    service_type_id: Optional[str] = None,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    """
    Sync historical assignments from Planning Center (one-time backfill)

    Args:
        lookback_days: How many days back to sync (default 730 = 2 years)
        service_type_id: Optional service type ID to sync (None = all active)
    """
    pco = get_pco_service()

    # Get service types to sync
    query = db.query(ServiceTypeModel).filter(ServiceTypeModel.is_active == True)
    if service_type_id:
        query = query.filter(ServiceTypeModel.id == service_type_id)

    service_types = query.all()

    if not service_types:
        return {"message": "No service types to sync", "schedules_created": 0}

    schedules_created = 0
    schedules_updated = 0
    assignments_created = 0
    errors = []

    logger.info(f"Starting historical sync for {len(service_types)} service type(s), {lookback_days} days back")

    for service_type in service_types:
        try:
            logger.info(f"Syncing historical data for: {service_type.name}")

            # Fetch past plans from PCO
            past_plans = await pco.get_plans_with_filter(
                service_type.pco_id,
                filter_type='past',
                lookback_days=lookback_days
            )

            logger.info(f"Found {len(past_plans)} past plans for {service_type.name}")

            for plan in past_plans:
                try:
                    plan_id = plan.get("id")
                    plan_attrs = plan.get("attributes", {})

                    title = plan_attrs.get("title") or "Untitled"
                    sort_date_str = plan_attrs.get("sort_date")

                    if not sort_date_str:
                        logger.warning(f"Plan {plan_id} has no sort_date, skipping")
                        continue

                    service_date = date_parser.parse(sort_date_str)
                    live_date = service_date - timedelta(hours=service_type.lead_time_hours)

                    # Check if schedule already exists
                    existing_schedule = db.query(ScheduleModel).filter(
                        ScheduleModel.pco_plan_id == plan_id
                    ).first()

                    if existing_schedule:
                        # Schedule already exists, skip
                        logger.debug(f"Schedule {plan_id} already exists, skipping")
                        continue

                    # Create new historical schedule
                    schedule = ScheduleModel(
                        service_type_id=service_type.id,
                        pco_plan_id=plan_id,
                        title=title,
                        service_date=service_date,
                        live_date=live_date,
                        status=ScheduleStatus.COMPLETED,  # Historical schedules are completed
                        is_live=False,
                        is_manual=False
                    )
                    db.add(schedule)
                    db.flush()  # Get schedule ID
                    schedules_created += 1

                    # Fetch team members for this plan
                    team_members = await pco.get_plan_people(service_type.pco_id, plan_id)

                    # Create assignments
                    for member in team_members:
                        member_attrs = member.get("attributes", {})
                        relationships = member.get("relationships", {})

                        # Get person ID
                        person_data = relationships.get("person", {}).get("data", {})
                        pco_person_id = person_data.get("id") if person_data else None

                        # Get position name
                        position_name = member_attrs.get("team_position_name")
                        if not position_name:
                            continue

                        # Find position in database
                        team_data = relationships.get("team", {}).get("data", {})
                        pco_team_id = team_data.get("id") if team_data else None

                        position = None
                        if pco_team_id:
                            team = db.query(TeamModel).filter(
                                TeamModel.pco_team_id == pco_team_id
                            ).first()
                            if team:
                                position = db.query(PositionModel).filter(
                                    PositionModel.team_id == team.id,
                                    PositionModel.name == position_name
                                ).first()

                        if not position:
                            position = db.query(PositionModel).filter(
                                PositionModel.name == position_name
                            ).first()

                        if not position:
                            continue

                        # Map PCO status
                        pco_status = member_attrs.get("status", "C")
                        if pco_status == "C":
                            assignment_status = AssignmentStatus.CONFIRMED
                        elif pco_status == "D":
                            assignment_status = AssignmentStatus.DECLINED
                        else:
                            assignment_status = AssignmentStatus.PENDING

                        # Create assignment
                        assignment = AssignmentModel(
                            schedule_id=schedule.id,
                            position_id=position.id,
                            person_name=member_attrs.get("name", "Unknown"),
                            pco_person_id=pco_person_id,
                            status=assignment_status,
                            person_email=None,
                            photo_url=None
                        )
                        db.add(assignment)
                        assignments_created += 1

                    # Commit after each plan
                    db.commit()
                    logger.debug(f"Created historical schedule: {title} ({plan_id})")

                except Exception as e:
                    logger.error(f"Error processing historical plan {plan.get('id')}: {e}", exc_info=True)
                    errors.append(f"Plan {plan.get('id')}: {str(e)}")
                    db.rollback()
                    continue

        except Exception as e:
            logger.error(f"Error syncing historical data for {service_type.name}: {e}", exc_info=True)
            errors.append(f"Service type {service_type.name}: {str(e)}")
            continue

    logger.info(f"Historical sync complete: {schedules_created} schedules created, {assignments_created} assignments created")

    return {
        "message": "Historical sync completed",
        "schedules_created": schedules_created,
        "schedules_updated": schedules_updated,
        "assignments_created": assignments_created,
        "service_types_synced": len(service_types),
        "errors": errors if errors else None
    }


@router.post("/recalculate", status_code=status.HTTP_202_ACCEPTED)
async def recalculate_statistics(
    position_specific: bool = False,
    db: Session = Depends(get_db)
):
    """
    Recalculate statistics for all people

    Args:
        position_specific: If True, also calculate per-position stats (slower)
    """
    stats_service = get_statistics_service(db)

    logger.info(f"Starting statistics recalculation (position_specific={position_specific})")
    count = stats_service.recalculate_all_statistics(position_specific=position_specific)

    return {
        "message": "Statistics recalculated successfully",
        "records_updated": count
    }


@router.get("/people/{pco_person_id}")
async def get_person_statistics(
    pco_person_id: str,
    position_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get statistics for a specific person"""
    stats_service = get_statistics_service(db)

    # Get cached statistics
    cached_stats = stats_service.get_person_statistics(pco_person_id, position_id)

    if not cached_stats:
        # Calculate on the fly if not cached
        logger.info(f"Statistics not cached for person {pco_person_id}, calculating...")
        stats = stats_service.calculate_person_statistics(pco_person_id, position_id)
        return {
            "pco_person_id": pco_person_id,
            "cached": False,
            **stats
        }

    return {
        "pco_person_id": cached_stats.pco_person_id,
        "person_name": cached_stats.person_name,
        "total_assignments": cached_stats.total_assignments,
        "total_confirmed": cached_stats.total_confirmed,
        "total_declined": cached_stats.total_declined,
        "total_pending": cached_stats.total_pending,
        "acceptance_rate": cached_stats.acceptance_rate,
        "first_assignment_date": cached_stats.first_assignment_date,
        "last_assignment_date": cached_stats.last_assignment_date,
        "last_calculated": cached_stats.last_calculated,
        "cached": True
    }


@router.get("/positions/{position_id}/people")
async def get_position_people_statistics(
    position_id: str,
    db: Session = Depends(get_db)
):
    """Get all people who have served in a position with their statistics"""
    stats_service = get_statistics_service(db)

    stats = stats_service.get_position_statistics(position_id)

    return {
        "position_id": position_id,
        "people": stats
    }
