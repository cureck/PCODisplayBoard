"""Statistics Service - Calculate and manage person statistics"""
from sqlalchemy import func, case
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

from app.models.database import (
    AssignmentModel, AssignmentStatus, ScheduleModel, ScheduleStatus,
    PersonStatisticsModel, PositionModel
)

logger = logging.getLogger(__name__)


class StatisticsService:
    """Service for calculating and managing person statistics"""

    def __init__(self, db: Session):
        self.db = db

    def calculate_person_statistics(
        self,
        pco_person_id: str,
        position_id: Optional[str] = None,
        lookback_days: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Calculate statistics for a person from assignment data

        Args:
            pco_person_id: PCO person ID
            position_id: Optional position ID to filter by
            lookback_days: Optional lookback period in days

        Returns:
            Dictionary with statistics
        """
        query = self.db.query(
            func.count(AssignmentModel.id).label('total_assignments'),
            func.sum(
                case((AssignmentModel.status == AssignmentStatus.CONFIRMED, 1), else_=0)
            ).label('confirmed'),
            func.sum(
                case((AssignmentModel.status == AssignmentStatus.DECLINED, 1), else_=0)
            ).label('declined'),
            func.sum(
                case((AssignmentModel.status == AssignmentStatus.PENDING, 1), else_=0)
            ).label('pending'),
            func.min(ScheduleModel.service_date).label('first_date'),
            func.max(ScheduleModel.service_date).label('last_date')
        ).join(
            ScheduleModel
        ).filter(
            AssignmentModel.pco_person_id == pco_person_id
        )

        # Filter by position if specified
        if position_id:
            query = query.filter(AssignmentModel.position_id == position_id)

        # Filter by date range if specified
        if lookback_days:
            cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)
            query = query.filter(ScheduleModel.service_date >= cutoff_date)

        result = query.first()

        if not result or result.total_assignments == 0:
            return {
                'total_assignments': 0,
                'confirmed': 0,
                'declined': 0,
                'pending': 0,
                'acceptance_rate': None,
                'first_assignment_date': None,
                'last_assignment_date': None
            }

        # Calculate acceptance rate: confirmed / (confirmed + declined) * 100
        confirmed = result.confirmed or 0
        declined = result.declined or 0
        total_responses = confirmed + declined

        # Only calculate acceptance rate if there are responses (confirmed or declined)
        acceptance_rate = None
        if total_responses > 0:
            acceptance_rate = round((confirmed / total_responses) * 100, 1)

        return {
            'total_assignments': result.total_assignments or 0,
            'confirmed': confirmed,
            'declined': declined,
            'pending': result.pending or 0,
            'acceptance_rate': acceptance_rate,
            'first_assignment_date': result.first_date,
            'last_assignment_date': result.last_date
        }

    def update_person_statistics(
        self,
        pco_person_id: str,
        position_id: Optional[str] = None
    ) -> PersonStatisticsModel:
        """
        Update or create statistics record for a person

        Args:
            pco_person_id: PCO person ID
            position_id: Optional position ID (None = overall stats)

        Returns:
            PersonStatisticsModel instance
        """
        # Calculate current statistics
        stats = self.calculate_person_statistics(pco_person_id, position_id)

        # Find or create statistics record
        stats_record = self.db.query(PersonStatisticsModel).filter(
            PersonStatisticsModel.pco_person_id == pco_person_id,
            PersonStatisticsModel.position_id == position_id if position_id else PersonStatisticsModel.position_id.is_(None)
        ).first()

        if not stats_record:
            # Get person name from most recent assignment
            assignment = self.db.query(AssignmentModel).filter(
                AssignmentModel.pco_person_id == pco_person_id
            ).order_by(AssignmentModel.created_at.desc()).first()

            stats_record = PersonStatisticsModel(
                pco_person_id=pco_person_id,
                person_name=assignment.person_name if assignment else "Unknown",
                position_id=position_id
            )
            self.db.add(stats_record)

        # Update statistics
        stats_record.total_assignments = stats['total_assignments']
        stats_record.total_confirmed = stats['confirmed']
        stats_record.total_declined = stats['declined']
        stats_record.total_pending = stats['pending']
        stats_record.acceptance_rate = stats['acceptance_rate']
        stats_record.first_assignment_date = stats['first_assignment_date']
        stats_record.last_assignment_date = stats['last_assignment_date']
        stats_record.last_calculated = datetime.utcnow()

        self.db.commit()
        self.db.refresh(stats_record)

        logger.info(f"Updated statistics for {stats_record.person_name} (PCO ID: {pco_person_id}): "
                    f"{stats['total_assignments']} assignments, {stats['acceptance_rate']}% acceptance rate")

        return stats_record

    def recalculate_all_statistics(self, position_specific: bool = False) -> int:
        """
        Recalculate statistics for all people who have assignments

        Args:
            position_specific: If True, also calculate per-position stats

        Returns:
            Number of statistics records updated
        """
        # Get all unique pco_person_ids
        unique_people = self.db.query(
            AssignmentModel.pco_person_id
        ).filter(
            AssignmentModel.pco_person_id.isnot(None)
        ).distinct().all()

        count = 0

        for (pco_person_id,) in unique_people:
            # Update overall statistics
            self.update_person_statistics(pco_person_id, position_id=None)
            count += 1

            # Update position-specific statistics if requested
            if position_specific:
                positions = self.db.query(
                    AssignmentModel.position_id
                ).filter(
                    AssignmentModel.pco_person_id == pco_person_id,
                    AssignmentModel.position_id.isnot(None)
                ).distinct().all()

                for (position_id,) in positions:
                    self.update_person_statistics(pco_person_id, position_id)
                    count += 1

        logger.info(f"Recalculated {count} statistics records")
        return count

    def get_person_statistics(
        self,
        pco_person_id: str,
        position_id: Optional[str] = None
    ) -> Optional[PersonStatisticsModel]:
        """
        Get cached statistics for a person

        Args:
            pco_person_id: PCO person ID
            position_id: Optional position ID (None = overall stats)

        Returns:
            PersonStatisticsModel or None if not found
        """
        return self.db.query(PersonStatisticsModel).filter(
            PersonStatisticsModel.pco_person_id == pco_person_id,
            PersonStatisticsModel.position_id == position_id if position_id else PersonStatisticsModel.position_id.is_(None)
        ).first()

    def get_position_statistics(self, position_id: str) -> List[Dict[str, Any]]:
        """
        Get all people who have served in a position, sorted by times scheduled

        Args:
            position_id: Position ID

        Returns:
            List of dictionaries with person stats
        """
        stats = self.db.query(PersonStatisticsModel).filter(
            PersonStatisticsModel.position_id == position_id
        ).order_by(
            PersonStatisticsModel.total_assignments.desc()
        ).all()

        return [
            {
                'pco_person_id': s.pco_person_id,
                'person_name': s.person_name,
                'total_assignments': s.total_assignments,
                'acceptance_rate': s.acceptance_rate,
                'last_assignment_date': s.last_assignment_date
            }
            for s in stats
        ]


def get_statistics_service(db: Session) -> StatisticsService:
    """Get statistics service instance"""
    return StatisticsService(db)
