"""Photos API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.models.database import (
    AssignmentModel, ScheduleModel, PositionModel,
    AssignmentStatus
)
from app.services.gdrive_service import get_gdrive_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/list")
async def list_available_photos():
    """List all photos available in Google Drive"""
    gdrive = get_gdrive_service()

    try:
        photos = await gdrive.list_photos()

        return {
            "count": len(photos),
            "photos": [
                {
                    "id": photo.get("id"),
                    "name": photo.get("name"),
                    "size": photo.get("size"),
                    "modified": photo.get("modifiedTime"),
                    "mimeType": photo.get("mimeType")
                }
                for photo in photos
            ]
        }
    except Exception as e:
        logger.error(f"Error listing photos: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list photos: {str(e)}"
        )


@router.post("/sync/{schedule_id}")
async def sync_photos_for_schedule(
    schedule_id: str,
    db: Session = Depends(get_db)
):
    """
    Sync photos for all assignments in a schedule

    Uses smart matching:
    1. Try to match "name-position.ext" first
    2. Fallback to "name.ext"
    """
    gdrive = get_gdrive_service()

    # Verify schedule exists
    schedule = db.query(ScheduleModel).filter(
        ScheduleModel.id == schedule_id
    ).first()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Get all confirmed assignments for this schedule with position info
    assignments = db.query(AssignmentModel).filter(
        AssignmentModel.schedule_id == schedule_id
    ).filter(
        (AssignmentModel.status == AssignmentStatus.CONFIRMED) |
        (AssignmentModel.status == "confirmed")
    ).options(
        joinedload(AssignmentModel.position)
    ).all()

    if not assignments:
        return {
            "message": "No confirmed assignments found for this schedule",
            "matched": 0,
            "unmatched": 0,
            "results": []
        }

    # Get available photos from Google Drive
    try:
        available_photos = await gdrive.list_photos()
    except Exception as e:
        logger.error(f"Error fetching photos from Google Drive: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch photos from Google Drive: {str(e)}"
        )

    if not available_photos:
        return {
            "message": "No photos found in Google Drive folder",
            "matched": 0,
            "unmatched": len(assignments),
            "results": [
                {
                    "person_name": a.person_name,
                    "position_name": a.position.name if a.position else "Unknown",
                    "matched": False,
                    "photo": None
                }
                for a in assignments
            ]
        }

    matched_count = 0
    unmatched_count = 0
    results = []

    # Try to match each assignment with a photo
    for assignment in assignments:
        person_name = assignment.person_name
        position_name = assignment.position.name if assignment.position else ""

        # Try to find a matching photo
        matched_photo = gdrive.match_photo_to_person(
            person_name,
            position_name,
            available_photos
        )

        if matched_photo:
            # Download photo to cache
            photo_url = await gdrive.download_photo(
                matched_photo.get("id"),
                matched_photo.get("name")
            )

            if photo_url:
                # Update assignment with photo URL
                # For now, we'll use the file name as the URL path
                assignment.photo_url = f"/api/photos/{matched_photo.get('name')}"
                assignment.photo_updated_at = datetime.utcnow()

                matched_count += 1
                results.append({
                    "person_name": person_name,
                    "position_name": position_name,
                    "matched": True,
                    "photo": matched_photo.get("name"),
                    "match_type": "name+position" if f"-{gdrive.normalize_name(position_name)}" in gdrive.normalize_name(matched_photo.get("name", "")) else "name_only"
                })
            else:
                unmatched_count += 1
                results.append({
                    "person_name": person_name,
                    "position_name": position_name,
                    "matched": False,
                    "photo": None,
                    "error": "Failed to download photo"
                })
        else:
            unmatched_count += 1
            results.append({
                "person_name": person_name,
                "position_name": position_name,
                "matched": False,
                "photo": None
            })

    # Commit all changes
    db.commit()

    return {
        "message": f"Photo sync complete: {matched_count} matched, {unmatched_count} unmatched",
        "total_assignments": len(assignments),
        "matched": matched_count,
        "unmatched": unmatched_count,
        "results": results
    }


@router.post("/sync-all")
async def sync_photos_all_schedules(db: Session = Depends(get_db)):
    """
    Sync photos for all live and upcoming schedules
    """
    # Get all live or upcoming schedules
    schedules = db.query(ScheduleModel).filter(
        (ScheduleModel.is_live == True) |
        (ScheduleModel.status == "upcoming")
    ).all()

    if not schedules:
        return {
            "message": "No live or upcoming schedules found",
            "schedules_processed": 0
        }

    total_matched = 0
    total_unmatched = 0
    schedule_results = []

    for schedule in schedules:
        try:
            result = await sync_photos_for_schedule(schedule.id, db)
            total_matched += result.get("matched", 0)
            total_unmatched += result.get("unmatched", 0)
            schedule_results.append({
                "schedule_id": schedule.id,
                "schedule_title": schedule.title,
                "matched": result.get("matched", 0),
                "unmatched": result.get("unmatched", 0)
            })
        except Exception as e:
            logger.error(f"Error syncing photos for schedule {schedule.id}: {e}")
            schedule_results.append({
                "schedule_id": schedule.id,
                "schedule_title": schedule.title,
                "error": str(e)
            })

    return {
        "message": f"Synced photos for {len(schedules)} schedules",
        "schedules_processed": len(schedules),
        "total_matched": total_matched,
        "total_unmatched": total_unmatched,
        "results": schedule_results
    }
