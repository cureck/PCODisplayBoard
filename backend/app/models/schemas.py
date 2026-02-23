"""Pydantic schemas for API validation"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ScheduleStatus(str, Enum):
    """Schedule status enum"""
    UPCOMING = "upcoming"
    LIVE = "live"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class AssignmentStatus(str, Enum):
    """Assignment status enum"""
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    PENDING = "pending"


# Service Type Schemas
class ServiceTypeBase(BaseModel):
    name: str
    pco_id: str
    is_active: bool = True
    lead_time_hours: int = 2


class ServiceTypeCreate(ServiceTypeBase):
    pass


class ServiceTypeUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    lead_time_hours: Optional[int] = None


class ServiceType(ServiceTypeBase):
    id: str
    last_synced: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Team Schemas
class TeamBase(BaseModel):
    name: str
    pco_team_id: str
    display_order: int = 0
    is_displayed: bool = True


class TeamCreate(TeamBase):
    service_type_id: str


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    display_order: Optional[int] = None
    is_displayed: Optional[bool] = None


class Team(TeamBase):
    id: str
    service_type_id: str
    created_at: datetime
    positions: Optional[List['Position']] = []  # Nested positions

    class Config:
        from_attributes = True


# Position Schemas
class PositionBase(BaseModel):
    name: str
    pco_position_id: str
    display_order: int = 0
    is_displayed: bool = True
    display_group_id: Optional[str] = None


class PositionCreate(PositionBase):
    team_id: str


class PositionUpdate(BaseModel):
    name: Optional[str] = None
    display_order: Optional[int] = None
    is_displayed: Optional[bool] = None
    display_group_id: Optional[str] = None


class Position(PositionBase):
    id: str
    team_id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Schedule Schemas
class ScheduleBase(BaseModel):
    title: str
    pco_plan_id: str
    service_date: datetime
    live_date: datetime


class ScheduleCreate(ScheduleBase):
    service_type_id: str


class ScheduleUpdate(BaseModel):
    title: Optional[str] = None
    service_date: Optional[datetime] = None
    live_date: Optional[datetime] = None
    is_manual: Optional[bool] = None
    status: Optional[ScheduleStatus] = None


class Schedule(ScheduleBase):
    id: str
    service_type_id: str
    is_live: bool
    is_manual: bool
    status: ScheduleStatus
    created_at: datetime
    updated_at: datetime
    service_type_name: Optional[str] = None

    class Config:
        from_attributes = True


# Assignment Schemas
class AssignmentBase(BaseModel):
    person_name: str
    person_email: Optional[EmailStr] = None
    pco_person_id: Optional[str] = None
    status: AssignmentStatus = AssignmentStatus.CONFIRMED


class AssignmentCreate(AssignmentBase):
    schedule_id: str
    position_id: str


class AssignmentUpdate(BaseModel):
    person_name: Optional[str] = None
    person_email: Optional[EmailStr] = None
    status: Optional[AssignmentStatus] = None
    override_person_name: Optional[str] = None


class Assignment(AssignmentBase):
    id: str
    schedule_id: str
    position_id: str
    photo_url: Optional[str] = None
    photo_updated_at: Optional[datetime] = None
    override_person_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    position: Optional['PositionWithTeam'] = None  # Nested position with team for detail views

    class Config:
        from_attributes = True


# Nested schemas for detail views
class PositionWithTeam(PositionBase):
    """Position with nested team for assignment details"""
    id: str
    team_id: str
    created_at: datetime
    team: Optional['TeamBase'] = None

    class Config:
        from_attributes = True


class TeamBase(BaseModel):
    """Base team info for nested relationships"""
    id: str
    name: str
    display_order: int
    is_displayed: bool

    class Config:
        from_attributes = True


# Display Group Schemas
class DisplayGroupBase(BaseModel):
    name: str
    display_order: int = 0
    layout: str = "grid"
    show_photos: bool = True


class DisplayGroupCreate(DisplayGroupBase):
    pass


class DisplayGroupUpdate(BaseModel):
    name: Optional[str] = None
    display_order: Optional[int] = None
    layout: Optional[str] = None
    show_photos: Optional[bool] = None


class DisplayGroup(DisplayGroupBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Photo Cache Schemas
class PhotoCache(BaseModel):
    id: str
    person_name: str
    person_email: Optional[str] = None
    google_drive_file_id: str
    local_path: str
    thumbnail_path: Optional[str] = None
    last_fetched: datetime
    cache_expires: datetime
    file_size: int

    class Config:
        from_attributes = True


# Display Mode Schemas
class DisplayPositionAssignment(BaseModel):
    """Assignment data for display mode"""
    person_name: str
    photo_url: Optional[str] = None
    status: AssignmentStatus
    # Statistics fields
    acceptance_rate: Optional[float] = None  # Percentage (0-100)
    times_scheduled: Optional[int] = None    # Total assignments count


class DisplayPosition(BaseModel):
    """Position with assignment for display"""
    id: str
    name: str
    assignments: List[DisplayPositionAssignment] = []


class DisplayPositionGroup(BaseModel):
    """Group of positions for TV display"""
    id: str
    name: str
    layout: str
    positions: List[DisplayPosition]


class DisplaySchedule(BaseModel):
    """Schedule info for display"""
    id: str
    title: str
    service_type_name: str
    service_date: datetime
    is_live: bool


class CurrentDisplay(BaseModel):
    """Complete display data for TV mode"""
    schedule: Optional[DisplaySchedule] = None
    groups: List[DisplayPositionGroup] = []


# Health Check Schema
class HealthCheck(BaseModel):
    status: str
    database: str
    pco_api: str
    gdrive_api: str
    last_sync: Optional[datetime] = None
    active_schedules: int
    cached_photos: int


# Resolve forward references
Team.model_rebuild()
Assignment.model_rebuild()
PositionWithTeam.model_rebuild()
