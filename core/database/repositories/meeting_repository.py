"""
Repository for meeting-related database operations.
Handles CRUD operations and queries for meetings.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import desc, and_, or_, func
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import SQLAlchemyError

from core.models.meeting import Meeting, MeetingType, MeetingStatus
from core.models.participant import Participant
from core.models.action_item import ActionItem
from core.models.decision import Decision
from core.database.connection import get_session

logger = logging.getLogger(__name__)


class MeetingRepository:
    """Repository for meeting-related database operations."""

    def __init__(self, session=None):
        """Initialize repository with session."""
        self.session = session

    def _get_session(self):
        """Get session, using provided one or creating a new one."""
        if self.session:
            return self.session
        return next(get_session())

    def exists_by_transcript(self, transcript: str) -> bool:
        """
        Check if meeting with similar transcript already exists.

        Args:
            transcript: Meeting transcript to check

        Returns:
            True if similar transcript exists, False otherwise
        """
        try:
            session = self._get_session()

            # Simple check for exact match
            # Could be improved with fuzzy matching or embedding similarity
            exists = (
                session.query(Meeting).filter(Meeting.transcript == transcript).first()
                is not None
            )

            if not self.session:
                session.close()

            return exists
        except Exception as e:
            logger.error(f"Error checking transcript existence: {e}")
            return False

    def create_meeting(
        self,
        user_id: int,
        team_id: int,
        metadata: Dict[str, Any],
        transcript: str = None,
        summary: str = None,
        file_path: str = None,
        file_type: str = None,
    ) -> Optional[Meeting]:
        """
        Create a new meeting record.

        Args:
            user_id: Creator user ID
            team_id: Team ID
            metadata: Meeting metadata
            transcript: Meeting transcript
            summary: Meeting summary
            file_path: Path to meeting file
            file_type: Type of meeting file

        Returns:
            Created meeting object
        """
        try:
            session = self._get_session()
            own_session = not self.session

            meeting = Meeting(
                title=metadata.get("title", "Untitled Meeting"),
                description=metadata.get("description", ""),
                meeting_type=metadata.get("meeting_type", MeetingType.REGULAR),
                status=metadata.get("status", MeetingStatus.COMPLETED),
                start_time=metadata.get("start_time"),
                end_time=metadata.get("end_time"),
                duration_minutes=metadata.get("duration_minutes"),
                transcript=transcript,
                summary=summary,
                file_path=file_path,
                file_type=file_type,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                creator_id=user_id,
                team_id=team_id,
                agenda=metadata.get("agenda"),
            )

            session.add(meeting)
            session.commit()
            session.refresh(meeting)

            # Add participants if provided
            if "participants" in metadata and isinstance(
                metadata["participants"], list
            ):
                for participant in metadata["participants"]:
                    p = Participant(
                        meeting_id=meeting.id,
                        user_id=participant.get("user_id"),
                        name=participant.get("name", "Unknown Participant"),
                        email=participant.get("email"),
                        is_present=True,
                    )
                    session.add(p)

                session.commit()

            if own_session:
                session.close()

            return meeting
        except Exception as e:
            logger.error(f"Error creating meeting: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return None

    def get_by_id(self, meeting_id: int) -> Optional[Meeting]:
        """Get meeting by ID with relationships loaded."""
        try:
            session = self._get_session()
            meeting = (
                session.query(Meeting)
                .options(
                    joinedload(Meeting.participants),
                    joinedload(Meeting.action_items),
                    joinedload(Meeting.decisions),
                )
                .filter(Meeting.id == meeting_id)
                .first()
            )

            if not self.session:
                session.close()

            return meeting
        except Exception as e:
            logger.error(f"Error getting meeting by ID: {e}")
            return None

    def get_meetings_by_user(self, user_id: int, limit: int = 50) -> List[Meeting]:
        """Get meetings created by a user."""
        try:
            session = self._get_session()
            meetings = (
                session.query(Meeting)
                .filter(Meeting.creator_id == user_id)
                .order_by(desc(Meeting.created_at))
                .limit(limit)
                .all()
            )

            if not self.session:
                session.close()

            return meetings
        except Exception as e:
            logger.error(f"Error getting meetings by user: {e}")
            return []

    def get_recent_meetings(
        self, team_ids: List[int], limit: int = 30
    ) -> List[Meeting]:
        """Get recent meetings for specified teams."""
        try:
            session = self._get_session()
            meetings = (
                session.query(Meeting)
                .filter(Meeting.team_id.in_(team_ids))
                .order_by(desc(Meeting.created_at))
                .limit(limit)
                .all()
            )

            if not self.session:
                session.close()

            return meetings
        except Exception as e:
            logger.error(f"Error getting recent meetings: {e}")
            return []

    def search_meetings(
        self, query: str, team_ids: List[int], limit: int = 20
    ) -> List[Meeting]:
        """
        Search meetings by title, description, transcript, or summary.
        Simple SQL LIKE query, not semantic search.
        """
        try:
            session = self._get_session()

            search_term = f"%{query}%"
            meetings = (
                session.query(Meeting)
                .filter(
                    and_(
                        Meeting.team_id.in_(team_ids),
                        or_(
                            Meeting.title.ilike(search_term),
                            Meeting.description.ilike(search_term),
                            Meeting.transcript.ilike(search_term),
                            Meeting.summary.ilike(search_term),
                        ),
                    )
                )
                .order_by(desc(Meeting.created_at))
                .limit(limit)
                .all()
            )

            if not self.session:
                session.close()

            return meetings
        except Exception as e:
            logger.error(f"Error searching meetings: {e}")
            return []

    def update_meeting(self, meeting_id: int, **kwargs) -> Optional[Meeting]:
        """Update meeting fields."""
        try:
            session = self._get_session()
            own_session = not self.session

            meeting = session.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                if own_session:
                    session.close()
                return None

            # Update fields
            for key, value in kwargs.items():
                if hasattr(meeting, key):
                    setattr(meeting, key, value)

            meeting.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(meeting)

            if own_session:
                session.close()

            return meeting
        except Exception as e:
            logger.error(f"Error updating meeting: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return None

    def delete_meeting(self, meeting_id: int) -> bool:
        """Delete a meeting."""
        try:
            session = self._get_session()
            own_session = not self.session

            meeting = session.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                if own_session:
                    session.close()
                return False

            session.delete(meeting)
            session.commit()

            if own_session:
                session.close()

            return True
        except Exception as e:
            logger.error(f"Error deleting meeting: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return False

    def get_meeting_stats(self, team_ids: List[int]) -> Dict[str, Any]:
        """Get meeting statistics for teams."""
        stats = {
            "total_meetings": 0,
            "total_action_items": 0,
            "avg_duration": 0,
            "by_type": {},
            "by_status": {},
            "recent_meetings": [],
        }

        try:
            session = self._get_session()

            # Total meetings
            stats["total_meetings"] = (
                session.query(Meeting).filter(Meeting.team_id.in_(team_ids)).count()
            )

            # Total action items
            stats["total_action_items"] = (
                session.query(ActionItem)
                .join(Meeting, Meeting.id == ActionItem.meeting_id)
                .filter(Meeting.team_id.in_(team_ids))
                .count()
            )

            # Average duration
            duration_result = (
                session.query(func.avg(Meeting.duration_minutes))
                .filter(Meeting.team_id.in_(team_ids))
                .scalar()
            )

            stats["avg_duration"] = int(duration_result) if duration_result else 0

            # Counts by type
            type_counts = (
                session.query(Meeting.meeting_type, func.count(Meeting.id))
                .filter(Meeting.team_id.in_(team_ids))
                .group_by(Meeting.meeting_type)
                .all()
            )

            for meeting_type, count in type_counts:
                stats["by_type"][meeting_type.value] = count

            # Counts by status
            status_counts = (
                session.query(Meeting.status, func.count(Meeting.id))
                .filter(Meeting.team_id.in_(team_ids))
                .group_by(Meeting.status)
                .all()
            )

            for status, count in status_counts:
                stats["by_status"][status.value] = count

            # Recent meetings
            stats["recent_meetings"] = [
                meeting.to_dict()
                for meeting in session.query(Meeting)
                .filter(Meeting.team_id.in_(team_ids))
                .order_by(desc(Meeting.created_at))
                .limit(5)
                .all()
            ]

            if not self.session:
                session.close()

            return stats
        except Exception as e:
            logger.error(f"Error getting meeting stats: {e}")
            return stats
