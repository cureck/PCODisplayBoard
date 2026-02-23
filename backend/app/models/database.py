"""Database models for Service Roster Display"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Float, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import uuid

from app.core.database import Base


def generate_uuid():
    """Generate a UUID string"""
    return str(uuid.uuid4())


class ScheduleStatus(enum.Enum):
    """Schedule status enum"""
    UPCOMING = "upcoming"
    LIVE = "live"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class AssignmentStatus(enum.Enum):
    """Assignment status enum"""
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    PENDING = "pending"


class ServiceTypeModel(Base):
    """Service Type - e.g., Sunday Morning, Wednesday Night"""
    __tablename__ = "service_types"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    pco_id = Column(String, unique=True, nullable=False)
    is_active = Column(Boolean, default=True)
    lead_time_hours = Column(Integer, default=2)
    last_synced = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    teams = relationship("TeamModel", back_populates="service_type", cascade="all, delete-orphan")
    schedules = relationship("ScheduleModel", back_populates="service_type", cascade="all, delete-orphan")


class TeamModel(Base):
    """Team - e.g., Production, Cameras, Band"""
    __tablename__ = "teams"

    id = Column(String, primary_key=True, default=generate_uuid)
    service_type_id = Column(String, ForeignKey("service_types.id"), nullable=False)
    pco_team_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    display_order = Column(Integer, default=0)
    is_displayed = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    service_type = relationship("ServiceTypeModel", back_populates="teams")
    positions = relationship("PositionModel", back_populates="team", cascade="all, delete-orphan")


class PositionModel(Base):
    """Position - e.g., Producer, Director, Jib"""
    __tablename__ = "positions"

    id = Column(String, primary_key=True, default=generate_uuid)
    team_id = Column(String, ForeignKey("teams.id"), nullable=False)
    pco_position_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    display_order = Column(Integer, default=0)
    is_displayed = Column(Boolean, default=True)
    display_group_id = Column(String, ForeignKey("display_groups.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    team = relationship("TeamModel", back_populates="positions")
    display_group = relationship("DisplayGroupModel", back_populates="positions")
    assignments = relationship("AssignmentModel", back_populates="position", cascade="all, delete-orphan")


class ScheduleModel(Base):
    """Schedule - a specific service date"""
    __tablename__ = "schedules"

    id = Column(String, primary_key=True, default=generate_uuid)
    service_type_id = Column(String, ForeignKey("service_types.id"), nullable=False)
    pco_plan_id = Column(String, unique=True, nullable=False)
    title = Column(String, nullable=False)
    service_date = Column(DateTime, nullable=False)
    live_date = Column(DateTime, nullable=False)
    is_live = Column(Boolean, default=False)
    is_manual = Column(Boolean, default=False)
    status = Column(SQLEnum(ScheduleStatus), default=ScheduleStatus.UPCOMING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    service_type = relationship("ServiceTypeModel", back_populates="schedules")
    assignments = relationship("AssignmentModel", back_populates="schedule", cascade="all, delete-orphan")


class AssignmentModel(Base):
    """Assignment - person assigned to a position for a schedule"""
    __tablename__ = "assignments"

    id = Column(String, primary_key=True, default=generate_uuid)
    schedule_id = Column(String, ForeignKey("schedules.id"), nullable=False)
    position_id = Column(String, ForeignKey("positions.id"), nullable=False)
    person_name = Column(String, nullable=False)
    person_email = Column(String, nullable=True)
    pco_person_id = Column(String, nullable=True)
    status = Column(SQLEnum(AssignmentStatus), default=AssignmentStatus.CONFIRMED)
    photo_url = Column(String, nullable=True)
    photo_updated_at = Column(DateTime, nullable=True)
    override_person_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    schedule = relationship("ScheduleModel", back_populates="assignments")
    position = relationship("PositionModel", back_populates="assignments")


class DisplayGroupModel(Base):
    """Display Group - for organizing positions in TV mode"""
    __tablename__ = "display_groups"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    display_order = Column(Integer, default=0)
    layout = Column(String, default="grid")  # grid, list, columns
    show_photos = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    positions = relationship("PositionModel", back_populates="display_group")


class PhotoCacheModel(Base):
    """Photo Cache - cached photos from Google Drive"""
    __tablename__ = "photo_cache"

    id = Column(String, primary_key=True, default=generate_uuid)
    person_name = Column(String, nullable=False, index=True)
    person_email = Column(String, nullable=True, index=True)
    google_drive_file_id = Column(String, nullable=False)
    local_path = Column(String, nullable=False)
    thumbnail_path = Column(String, nullable=True)
    last_fetched = Column(DateTime, nullable=False)
    cache_expires = Column(DateTime, nullable=False)
    file_size = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class PersonStatisticsModel(Base):
    """Person Statistics - tracks acceptance rates and assignment counts"""
    __tablename__ = "person_statistics"

    id = Column(String, primary_key=True, default=generate_uuid)
    pco_person_id = Column(String, nullable=False, index=True)
    person_name = Column(String, nullable=False)
    position_id = Column(String, ForeignKey("positions.id"), nullable=True)  # NULL = overall stats for all positions

    # Statistics counters
    total_assignments = Column(Integer, default=0)      # Total times scheduled (includes declined)
    total_confirmed = Column(Integer, default=0)        # Times accepted
    total_declined = Column(Integer, default=0)         # Times declined
    total_pending = Column(Integer, default=0)          # Times no response/pending

    # Calculated fields
    acceptance_rate = Column(Float, nullable=True)      # confirmed / (confirmed + declined) * 100

    # Metadata
    first_assignment_date = Column(DateTime, nullable=True)
    last_assignment_date = Column(DateTime, nullable=True)
    last_calculated = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    position = relationship("PositionModel")
