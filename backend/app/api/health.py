"""Health check endpoint"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.database import get_db
from app.models.schemas import HealthCheck
from app.models.database import ServiceTypeModel, PhotoCacheModel, ScheduleModel
from app.services.pco_service import get_pco_service
from app.services.gdrive_service import get_gdrive_service
from app.core.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""

    # Check database connectivity
    try:
        db.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "error"

    # Check PCO API
    pco_status = "not_configured"
    if settings.PCO_CLIENT_ID and settings.PCO_CLIENT_SECRET:
        try:
            pco = get_pco_service()
            if await pco.test_connection():
                pco_status = "connected"
            else:
                pco_status = "error"
        except Exception:
            pco_status = "error"

    # Check Google Drive API
    gdrive_status = "not_configured"
    if settings.GDRIVE_FOLDER_ID:
        try:
            gdrive = get_gdrive_service()
            if gdrive.service:
                gdrive_status = "connected"
            else:
                gdrive_status = "error"
        except Exception:
            gdrive_status = "error"

    # Get last sync time
    last_service = db.query(ServiceTypeModel).order_by(
        ServiceTypeModel.last_synced.desc()
    ).first()
    last_sync = last_service.last_synced if last_service else None

    # Count active schedules
    active_schedules = db.query(ScheduleModel).filter(
        ScheduleModel.is_live == True
    ).count()

    # Count cached photos
    cached_photos = db.query(PhotoCacheModel).count()

    # Overall status
    overall_status = "healthy"
    if db_status != "connected":
        overall_status = "unhealthy"
    elif pco_status == "error" or gdrive_status == "error":
        overall_status = "degraded"

    return HealthCheck(
        status=overall_status,
        database=db_status,
        pco_api=pco_status,
        gdrive_api=gdrive_status,
        last_sync=last_sync,
        active_schedules=active_schedules,
        cached_photos=cached_photos
    )
