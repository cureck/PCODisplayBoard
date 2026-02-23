"""Teams API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.core.database import get_db
from app.models.database import TeamModel, ServiceTypeModel
from app.models.schemas import Team, TeamCreate, TeamUpdate

router = APIRouter()


@router.get("/service-types/{service_type_id}/teams", response_model=List[Team])
async def list_teams_for_service_type(
    service_type_id: str,
    db: Session = Depends(get_db)
):
    """List teams for a service type"""
    # Verify service type exists
    service_type = db.query(ServiceTypeModel).filter(
        ServiceTypeModel.id == service_type_id
    ).first()

    if not service_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service type not found"
        )

    teams = db.query(TeamModel).filter(
        TeamModel.service_type_id == service_type_id
    ).options(
        joinedload(TeamModel.positions)
    ).order_by(TeamModel.display_order).all()

    return teams


@router.patch("/{team_id}", response_model=Team)
async def update_team(
    team_id: str,
    team_update: TeamUpdate,
    db: Session = Depends(get_db)
):
    """Update a team"""
    db_team = db.query(TeamModel).filter(TeamModel.id == team_id).first()

    if not db_team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Update fields
    update_data = team_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_team, field, value)

    db.commit()
    db.refresh(db_team)
    return db_team
