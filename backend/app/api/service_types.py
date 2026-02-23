"""Service Types API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.core.database import get_db
from app.models.database import ServiceTypeModel, TeamModel, PositionModel
from app.models.schemas import ServiceType, ServiceTypeCreate, ServiceTypeUpdate
from app.services.pco_service import get_pco_service

router = APIRouter()


@router.get("", response_model=List[ServiceType])
async def list_service_types(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all service types"""
    service_types = db.query(ServiceTypeModel).offset(skip).limit(limit).all()
    return service_types


@router.post("", response_model=ServiceType, status_code=status.HTTP_201_CREATED)
async def create_service_type(
    service_type: ServiceTypeCreate,
    db: Session = Depends(get_db)
):
    """Create a new service type"""
    # Check if PCO ID already exists
    existing = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.pco_id == service_type.pco_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Service type with PCO ID {service_type.pco_id} already exists"
        )

    db_service_type = ServiceTypeModel(**service_type.dict())
    db.add(db_service_type)
    db.commit()
    db.refresh(db_service_type)
    return db_service_type


@router.get("/available", response_model=List[dict])
async def get_available_service_types():
    """Get available service types from Planning Center Online"""
    pco = get_pco_service()

    try:
        service_types = await pco.get_service_types()

        # Format for frontend
        return [
            {
                "id": st.get("id"),
                "name": st.get("attributes", {}).get("name", "Unknown"),
                "archived": st.get("attributes", {}).get("archived", False)
            }
            for st in service_types
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch service types from PCO: {str(e)}"
        )


@router.get("/{service_type_id}", response_model=ServiceType)
async def get_service_type(
    service_type_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific service type"""
    service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == service_type_id
    ).first()

    if not service_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service type not found"
        )

    return service_type


@router.patch("/{service_type_id}", response_model=ServiceType)
async def update_service_type(
    service_type_id: str,
    service_type_update: ServiceTypeUpdate,
    db: Session = Depends(get_db)
):
    """Update a service type"""
    db_service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == service_type_id
    ).first()

    if not db_service_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service type not found"
        )

    # Update fields
    update_data = service_type_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_service_type, field, value)

    db.commit()
    db.refresh(db_service_type)
    return db_service_type


@router.delete("/{service_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_service_type(
    service_type_id: str,
    db: Session = Depends(get_db)
):
    """Delete a service type"""
    db_service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == service_type_id
    ).first()

    if not db_service_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service type not found"
        )

    db.delete(db_service_type)
    db.commit()
    return None


@router.post("/{service_type_id}/sync", response_model=ServiceType)
async def sync_service_type(
    service_type_id: str,
    db: Session = Depends(get_db)
):
    """Sync teams and positions from Planning Center"""
    db_service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == service_type_id
    ).first()

    if not db_service_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service type not found"
        )

    pco = get_pco_service()

    try:
        # Fetch teams from PCO
        teams = await pco.get_teams(db_service_type.pco_id)

        for team_data in teams:
            team_id = team_data.get("id")
            team_name = team_data.get("attributes", {}).get("name", "Unknown")

            # Create or update team
            db_team = db.query(TeamModel).filter(
                TeamModel.pco_team_id == team_id,
                TeamModel.service_type_id == db_service_type.id
            ).first()

            if not db_team:
                db_team = TeamModel(
                    service_type_id=db_service_type.id,
                    pco_team_id=team_id,
                    name=team_name,
                    display_order=0,
                    is_displayed=True
                )
                db.add(db_team)
                db.flush()

            # Fetch positions for this team
            positions = await pco.get_team_positions(db_service_type.pco_id, team_id)

            for pos_data in positions:
                pos_id = pos_data.get("id")
                pos_name = pos_data.get("attributes", {}).get("name", "Unknown")

                # Create or update position
                db_position = db.query(PositionModel).filter(
                    PositionModel.pco_position_id == pos_id,
                    PositionModel.team_id == db_team.id
                ).first()

                if not db_position:
                    db_position = PositionModel(
                        team_id=db_team.id,
                        pco_position_id=pos_id,
                        name=pos_name,
                        display_order=0,
                        is_displayed=True
                    )
                    db.add(db_position)

        # Update last synced timestamp
        db_service_type.last_synced = datetime.utcnow()
        db.commit()
        db.refresh(db_service_type)

        return db_service_type

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync from PCO: {str(e)}"
        )
