"""Schedules API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from dateutil import parser as date_parser
import logging

from app.core.database import get_db
from app.models.database import (
    ScheduleModel, ScheduleStatus,
    ServiceTypeModel, PositionModel, AssignmentModel, TeamModel, AssignmentStatus
)
from app.models.schemas import Schedule, ScheduleCreate, ScheduleUpdate
from app.services.pco_service import get_pco_service

logger = logging.getLogger(__name__)

router = APIRouter()


def auto_activate_schedules(db: Session):
    """Automatically activate/deactivate schedules based on their live_date and service_date"""
    now = datetime.utcnow()

    # Find the schedule that should be live based on live_date
    # The schedule with the most recent live_date that has passed
    should_be_live = db.query(ScheduleModel).filter(
        ScheduleModel.live_date <= now,
        ScheduleModel.status.in_([ScheduleStatus.UPCOMING, ScheduleStatus.LIVE])
    ).order_by(
        ScheduleModel.live_date.desc()
    ).first()

    if should_be_live:
        # Check if service has ended (service_date + 3 hours)
        service_end_time = should_be_live.service_date + timedelta(hours=3)

        if now > service_end_time:
            # Service has ended, mark as completed and don't activate
            logger.info(f"Schedule '{should_be_live.title}' service has ended, marking as completed")
            should_be_live.is_live = False
            should_be_live.status = ScheduleStatus.COMPLETED
            should_be_live = None  # Don't activate this one

    # Deactivate ALL currently live schedules
    currently_live = db.query(ScheduleModel).filter(
        ScheduleModel.is_live == True
    ).all()

    for schedule in currently_live:
        if should_be_live and schedule.id == should_be_live.id:
            # This one should stay live, skip it
            continue

        logger.info(f"Deactivating schedule '{schedule.title}' (was {'manual' if schedule.is_manual else 'automatic'})")
        schedule.is_live = False

        # Check if service time has passed
        service_end_time = schedule.service_date + timedelta(hours=3)
        if now > service_end_time:
            schedule.status = ScheduleStatus.COMPLETED
            logger.info(f"  -> Marked as completed (service ended)")
        else:
            schedule.status = ScheduleStatus.UPCOMING
            logger.info(f"  -> Returned to upcoming")

    # Activate the schedule that should be live (OVERRIDE any manual setting)
    if should_be_live and not should_be_live.is_live:
        logger.info(f"Auto-activating schedule '{should_be_live.title}' (live_date: {should_be_live.live_date})")
        should_be_live.is_live = True
        should_be_live.is_manual = False  # Mark as automatic
        should_be_live.status = ScheduleStatus.LIVE

    db.commit()

    return should_be_live


async def refresh_schedule_assignments(
    db: Session,
    pco,
    service_type: ServiceTypeModel,
    schedule: ScheduleModel
):
    """Helper function to refresh team member assignments for a schedule"""
    # Fetch team members for this plan
    team_members = await pco.get_plan_people(service_type.pco_id, schedule.pco_plan_id)

    logger.debug(f"Found {len(team_members)} team members for plan {schedule.pco_plan_id}")

    # Track which assignments we've seen (to detect removed team members)
    seen_assignment_ids = set()

    # Upsert assignments for each team member (preserves historical data)
    for member in team_members:
        member_attrs = member.get("attributes", {})
        member_id = member.get("id")

        # Get person info from relationships
        relationships = member.get("relationships", {})
        person = relationships.get("person", {})
        person_data = person.get("data", {})
        pco_person_id = person_data.get("id") if person_data else None

        # Get position NAME from attributes
        position_name = member_attrs.get("team_position_name")

        if not position_name:
            logger.warning(f"Team member has no position name (ID: {member_id}), skipping: {member_attrs.get('name', 'Unknown')}")
            continue

        # Get team ID from relationships to narrow down the search
        team_data = relationships.get("team", {}).get("data", {})
        pco_team_id = team_data.get("id") if team_data else None

        # Find the matching position in our database by NAME and team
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

        # Fallback: try to find by name alone
        if not position:
            position = db.query(PositionModel).filter(
                PositionModel.name == position_name
            ).first()

        if not position:
            logger.warning(f"Position '{position_name}' not found in database, skipping assignment for {member_attrs.get('name', 'Unknown')}")
            continue

        # Only create assignment if position is displayed
        if not position.is_displayed:
            logger.debug(f"Position {position.name} is not displayed, skipping assignment")
            continue

        # Get person name
        person_name = member_attrs.get("name", "Unknown")

        # Map PCO status to our enum
        pco_status = member_attrs.get("status", "C")
        if pco_status == "C":
            assignment_status = AssignmentStatus.CONFIRMED
        elif pco_status == "D":
            assignment_status = AssignmentStatus.DECLINED
        else:  # "U" or anything else
            assignment_status = AssignmentStatus.PENDING

        # Upsert: Find existing assignment or create new one
        existing_assignment = db.query(AssignmentModel).filter(
            AssignmentModel.schedule_id == schedule.id,
            AssignmentModel.position_id == position.id,
            AssignmentModel.pco_person_id == pco_person_id
        ).first()

        if existing_assignment:
            # Update existing assignment (person name or status may have changed)
            existing_assignment.person_name = person_name
            existing_assignment.status = assignment_status
            existing_assignment.updated_at = datetime.utcnow()
            assignment = existing_assignment
            seen_assignment_ids.add(assignment.id)
            logger.debug(f"Updated assignment for {person_name} at {position.name}")
        else:
            # Create new assignment
            assignment = AssignmentModel(
                schedule_id=schedule.id,
                position_id=position.id,
                person_name=person_name,
                pco_person_id=pco_person_id,
                status=assignment_status,
                person_email=None,
                photo_url=None
            )
            db.add(assignment)
            db.flush()  # Get the ID
            seen_assignment_ids.add(assignment.id)
            logger.debug(f"Created new assignment for {person_name} at {position.name}")


@router.get("", response_model=List[Schedule])
async def list_schedules(
    status_filter: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all schedules with optional status filter"""
    from sqlalchemy.orm import joinedload

    query = db.query(ScheduleModel).options(joinedload(ScheduleModel.service_type))

    if status_filter:
        try:
            status_enum = ScheduleStatus(status_filter)
            query = query.filter(ScheduleModel.status == status_enum)
        except ValueError:
            pass

    schedules = query.order_by(
        ScheduleModel.service_date.desc()
    ).offset(skip).limit(limit).all()

    # Populate service_type_name
    result = []
    for schedule in schedules:
        schedule_dict = Schedule.from_orm(schedule).dict()
        schedule_dict['service_type_name'] = schedule.service_type.name if schedule.service_type else None
        result.append(schedule_dict)

    return result


@router.get("/current", response_model=Optional[Schedule])
async def get_current_schedule(db: Session = Depends(get_db)):
    """Get currently live schedule"""
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.is_live == True
    ).first()

    return schedule


@router.get("/{schedule_id}", response_model=Schedule)
async def get_schedule(
    schedule_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific schedule"""
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.id == schedule_id
    ).first()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    return schedule


@router.post("/refresh", status_code=status.HTTP_202_ACCEPTED)
async def refresh_schedules(db: Session = Depends(get_db)):
    """Refresh schedules from Planning Center"""
    pco = get_pco_service()

    # Get all active service types
    service_types = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.is_active == True
    ).all()

    if not service_types:
        return {"message": "No active service types to sync", "schedules_created": 0}

    schedules_created = 0
    schedules_updated = 0
    errors = []

    for service_type in service_types:
        try:
            logger.info(f"Syncing schedules for service type: {service_type.name} (PCO ID: {service_type.pco_id})")

            # STEP 1: Refresh existing schedules (non-archived) by fetching their specific plan from PCO
            existing_schedules = db.query(ScheduleModel).filter(
                ScheduleModel.service_type_id == service_type.id,
                ScheduleModel.status != ScheduleStatus.ARCHIVED
            ).all()

            logger.info(f"Refreshing {len(existing_schedules)} existing schedules for {service_type.name}")

            for existing_schedule in existing_schedules:
                try:
                    # Fetch the specific plan from PCO
                    plan = await pco.get_plan(service_type.pco_id, existing_schedule.pco_plan_id)

                    if plan:
                        plan_attrs = plan.get("attributes", {})
                        title = plan_attrs.get("title") or "Untitled"
                        sort_date_str = plan_attrs.get("sort_date")

                        if sort_date_str:
                            service_date = date_parser.parse(sort_date_str)
                            live_date = service_date - timedelta(hours=service_type.lead_time_hours)

                            # Update schedule info
                            existing_schedule.title = title
                            existing_schedule.service_date = service_date
                            existing_schedule.live_date = live_date
                            existing_schedule.updated_at = datetime.utcnow()

                            # Refresh team members
                            await refresh_schedule_assignments(db, pco, service_type, existing_schedule)

                            schedules_updated += 1
                            logger.info(f"Refreshed existing schedule: {title} ({existing_schedule.pco_plan_id})")
                    else:
                        logger.warning(f"Plan {existing_schedule.pco_plan_id} not found in PCO, skipping")

                except Exception as e:
                    logger.error(f"Error refreshing schedule {existing_schedule.pco_plan_id}: {e}", exc_info=True)
                    errors.append(f"Schedule {existing_schedule.pco_plan_id}: {str(e)}")
                    continue

            # STEP 2: Fetch upcoming/future plans from PCO to create new schedules
            plans = await pco.get_plans(service_type.pco_id)

            if not plans:
                logger.warning(f"No plans found for service type: {service_type.name}")
                continue

            for plan in plans:
                try:
                    plan_id = plan.get("id")
                    plan_attrs = plan.get("attributes", {})

                    # Get plan title and dates
                    title = plan_attrs.get("title") or "Untitled"  # Use 'or' to handle None values
                    sort_date_str = plan_attrs.get("sort_date")

                    logger.debug(f"Processing plan {plan_id}: title='{title}', sort_date={sort_date_str}")

                    if not sort_date_str:
                        logger.warning(f"Plan {plan_id} has no sort_date, skipping")
                        continue

                    # Parse the service date
                    service_date = date_parser.parse(sort_date_str)

                    # Calculate live date (when schedule should go live)
                    live_date = service_date - timedelta(hours=service_type.lead_time_hours)

                    # Check if schedule already exists
                    existing_schedule = db.query(ScheduleModel).filter(
                        ScheduleModel.pco_plan_id == plan_id
                    ).first()

                    if existing_schedule:
                        # Update existing schedule
                        existing_schedule.title = title
                        existing_schedule.service_date = service_date
                        existing_schedule.live_date = live_date
                        existing_schedule.updated_at = datetime.utcnow()
                        schedule = existing_schedule
                        schedules_updated += 1
                        logger.info(f"Updated schedule: {title} ({plan_id})")
                    else:
                        # Create new schedule
                        schedule = ScheduleModel(
                            service_type_id=service_type.id,
                            pco_plan_id=plan_id,
                            title=title,
                            service_date=service_date,
                            live_date=live_date,
                            status=ScheduleStatus.UPCOMING,
                            is_live=False,
                            is_manual=False
                        )
                        db.add(schedule)
                        schedules_created += 1
                        logger.info(f"Created schedule: {title} ({plan_id})")

                    # Flush to get the schedule ID
                    db.flush()

                    # Refresh team member assignments (skip if already updated in STEP 1)
                    if plan_id not in [s.pco_plan_id for s in existing_schedules]:
                        await refresh_schedule_assignments(db, pco, service_type, schedule)

                except Exception as e:
                    logger.error(f"Error processing plan {plan.get('id')}: {e}", exc_info=True)
                    errors.append(f"Plan {plan.get('id')}: {str(e)}")
                    db.rollback()  # Rollback the transaction before continuing
                    # Refetch service_type after rollback to avoid detached instance issues
                    service_type = db.query(ServiceTypeModel).filter(
                        ServiceTypeModel.id == service_type.id
                    ).first()
                    continue

            # Refetch service_type to ensure it's attached (in case of previous rollback)
            service_type = db.query(ServiceTypeModel).filter(
                ServiceTypeModel.id == service_type.id
            ).first()

            # Update last synced timestamp for this service type
            if service_type:
                service_type.last_synced = datetime.utcnow()

        except Exception as e:
            logger.error(f"Error syncing service type {service_type.name}: {e}", exc_info=True)
            errors.append(f"Service type {service_type.name}: {str(e)}")
            continue

    # Commit all changes
    db.commit()

    # Auto-activate schedules based on their live_date
    logger.info("Running automatic schedule activation check...")
    auto_activate_schedules(db)

    # Automatically sync photos for all updated schedules
    photos_matched = 0
    photos_unmatched = 0
    try:
        from app.services.gdrive_service import get_gdrive_service
        gdrive = get_gdrive_service()

        if gdrive.service:
            logger.info("Automatically syncing photos for updated schedules...")

            # Get all live or upcoming schedules
            schedules_to_sync = db.query(ScheduleModel).filter(
                (ScheduleModel.is_live == True) |
                (ScheduleModel.status == ScheduleStatus.UPCOMING)
            ).all()

            if schedules_to_sync:
                # Get available photos
                available_photos = await gdrive.list_photos()

                for schedule in schedules_to_sync:
                    # Get confirmed assignments
                    assignments = db.query(AssignmentModel).filter(
                        AssignmentModel.schedule_id == schedule.id
                    ).filter(
                        (AssignmentModel.status == AssignmentStatus.CONFIRMED) |
                        (AssignmentModel.status == "confirmed")
                    ).options(
                        joinedload(AssignmentModel.position)
                    ).all()

                    for assignment in assignments:
                        if not assignment.position:
                            continue

                        person_name = assignment.person_name
                        position_name = assignment.position.name

                        # Try to find matching photo
                        matched_photo = gdrive.match_photo_to_person(
                            person_name,
                            position_name,
                            available_photos
                        )

                        if matched_photo:
                            # Download photo
                            photo_path = await gdrive.download_photo(
                                matched_photo.get("id"),
                                matched_photo.get("name")
                            )

                            if photo_path:
                                assignment.photo_url = f"/api/photos/{matched_photo.get('name')}"
                                assignment.photo_updated_at = datetime.utcnow()
                                photos_matched += 1
                            else:
                                photos_unmatched += 1
                        else:
                            photos_unmatched += 1

                db.commit()
                logger.info(f"Photo sync complete: {photos_matched} matched, {photos_unmatched} unmatched")
    except Exception as e:
        logger.error(f"Error during automatic photo sync: {e}", exc_info=True)

    result = {
        "message": "Schedule refresh completed",
        "schedules_created": schedules_created,
        "schedules_updated": schedules_updated,
        "service_types_synced": len(service_types),
        "photos_matched": photos_matched,
        "photos_unmatched": photos_unmatched,
        "errors": errors if errors else None
    }

    logger.info(f"Schedule sync complete: {schedules_created} created, {schedules_updated} updated")

    return result


@router.post("/{schedule_id}/activate", response_model=Schedule)
async def activate_schedule(
    schedule_id: str,
    db: Session = Depends(get_db)
):
    """Manually activate a schedule"""
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.id == schedule_id
    ).first()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Deactivate any currently live schedule
    current_live = db.query(ScheduleModel).filter(
        ScheduleModel.is_live == True
    ).all()

    now = datetime.utcnow()
    for live_schedule in current_live:
        live_schedule.is_live = False

        # Manual schedules always return to upcoming (allow re-activation)
        if live_schedule.is_manual:
            live_schedule.status = ScheduleStatus.UPCOMING
        else:
            # Check if service time has passed (with 3 hour cushion) for automatic schedules
            service_end_time = live_schedule.service_date + timedelta(hours=3)
            if now > service_end_time:
                # Service has ended, mark as completed
                live_schedule.status = ScheduleStatus.COMPLETED
            else:
                # Automatic schedule that hasn't ended yet, return to upcoming
                live_schedule.status = ScheduleStatus.UPCOMING

    # Activate this schedule
    schedule.is_live = True
    schedule.is_manual = True
    schedule.status = ScheduleStatus.LIVE

    db.commit()
    db.refresh(schedule)
    return schedule


@router.post("/{schedule_id}/deactivate", response_model=Schedule)
async def deactivate_schedule(
    schedule_id: str,
    db: Session = Depends(get_db)
):
    """Deactivate a schedule"""
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.id == schedule_id
    ).first()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    schedule.is_live = False

    # Manual schedules always return to upcoming (allow re-activation)
    # Only auto schedules are time-based
    if schedule.is_manual:
        schedule.status = ScheduleStatus.UPCOMING
        logger.info(f"Manual schedule '{schedule.title}' deactivated and returned to upcoming")
    else:
        # Only mark as completed if service time has passed (with 3 hour cushion)
        now = datetime.utcnow()
        service_end_time = schedule.service_date + timedelta(hours=3)

        if now > service_end_time:
            # Service has ended, mark as completed
            schedule.status = ScheduleStatus.COMPLETED
            logger.info(f"Schedule '{schedule.title}' deactivated and marked as completed (service time passed)")
        else:
            # Service hasn't ended yet, return to upcoming so it can be reactivated
            schedule.status = ScheduleStatus.UPCOMING
            logger.info(f"Schedule '{schedule.title}' deactivated and returned to upcoming (service time not yet passed)")

    db.commit()
    db.refresh(schedule)
    return schedule


@router.post("/auto-activate", status_code=status.HTTP_200_OK)
async def trigger_auto_activate(db: Session = Depends(get_db)):
    """Manually trigger automatic schedule activation check"""
    logger.info("Manual trigger of automatic schedule activation")
    active_schedule = auto_activate_schedules(db)

    if active_schedule:
        return {
            "message": "Auto-activation complete",
            "active_schedule": {
                "id": active_schedule.id,
                "title": active_schedule.title,
                "service_date": active_schedule.service_date.isoformat(),
                "live_date": active_schedule.live_date.isoformat(),
                "is_manual": active_schedule.is_manual
            }
        }
    else:
        return {
            "message": "Auto-activation complete",
            "active_schedule": None
        }
