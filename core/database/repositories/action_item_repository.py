"""
Repository for action item-related database operations.
Handles CRUD operations and queries for action items.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import desc, and_, or_, func
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import SQLAlchemyError

from core.models.action_item import (
    ActionItem,
    ActionItemStatus,
    ActionItemPriority,
    Tag,
)
from core.models.user import User
from core.database.connection import get_session

logger = logging.getLogger(__name__)


class ActionItemRepository:
    """Repository for action item-related database operations."""

    def __init__(self, session=None):
        """Initialize repository with session."""
        self.session = session

    def _get_session(self):
        """Get session, using provided one or creating a new one."""
        if self.session:
            return self.session
        return next(get_session())

    def create_action_item(
        self, meeting_id: int, data: Dict[str, Any]
    ) -> Optional[ActionItem]:
        """
        Create a new action item.

        Args:
            meeting_id: Meeting ID the action item belongs to
            data: Action item data

        Returns:
            Created action item object
        """
        try:
            session = self._get_session()
            own_session = not self.session

            action_item = ActionItem(
                meeting_id=meeting_id,
                description=data.get("description", ""),
                status=data.get("status", ActionItemStatus.NOT_STARTED),
                priority=data.get("priority", ActionItemPriority.MEDIUM),
                assigned_to=data.get("assigned_to"),
                deadline=data.get("deadline"),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            session.add(action_item)
            session.commit()
            session.refresh(action_item)

            # Add tags if provided
            if "tags" in data and data["tags"]:
                for tag_id in data["tags"]:
                    tag = session.query(Tag).filter(Tag.id == tag_id).first()
                    if tag:
                        action_item.tags.append(tag)
                session.commit()

            if own_session:
                session.close()

            return action_item
        except Exception as e:
            logger.error(f"Error creating action item: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return None

    def get_by_id(self, action_item_id: int) -> Optional[ActionItem]:
        """Get action item by ID with relationships loaded."""
        try:
            session = self._get_session()
            action_item = (
                session.query(ActionItem)
                .options(
                    joinedload(ActionItem.tags), joinedload(ActionItem.assigned_user)
                )
                .filter(ActionItem.id == action_item_id)
                .first()
            )

            if not self.session:
                session.close()

            return action_item
        except Exception as e:
            logger.error(f"Error getting action item by ID: {e}")
            return None

    def get_by_meeting(self, meeting_id: int) -> List[ActionItem]:
        """Get all action items for a meeting."""
        try:
            session = self._get_session()
            action_items = (
                session.query(ActionItem)
                .options(
                    joinedload(ActionItem.tags), joinedload(ActionItem.assigned_user)
                )
                .filter(ActionItem.meeting_id == meeting_id)
                .all()
            )

            if not self.session:
                session.close()

            return action_items
        except Exception as e:
            logger.error(f"Error getting action items by meeting: {e}")
            return []

    def get_by_user(
        self, user_id: int, status: Optional[List[ActionItemStatus]] = None
    ) -> List[ActionItem]:
        """Get action items assigned to a user with optional status filter."""
        try:
            session = self._get_session()
            query = (
                session.query(ActionItem)
                .options(joinedload(ActionItem.tags), joinedload(ActionItem.meeting))
                .filter(ActionItem.assigned_to == user_id)
            )

            if status:
                query = query.filter(ActionItem.status.in_([s for s in status]))

            action_items = query.order_by(desc(ActionItem.created_at)).all()

            if not self.session:
                session.close()

            return action_items
        except Exception as e:
            logger.error(f"Error getting action items by user: {e}")
            return []

    def update_action_item(
        self, action_item_id: int, data: Dict[str, Any]
    ) -> Optional[ActionItem]:
        """Update action item fields."""
        try:
            session = self._get_session()
            own_session = not self.session

            action_item = (
                session.query(ActionItem)
                .filter(ActionItem.id == action_item_id)
                .first()
            )
            if not action_item:
                if own_session:
                    session.close()
                return None

            # Update fields
            for field in [
                "description",
                "status",
                "priority",
                "assigned_to",
                "deadline",
            ]:
                if field in data:
                    setattr(action_item, field, data[field])

            # Handle special case for status change to completed
            if "status" in data and data["status"] == ActionItemStatus.COMPLETED:
                action_item.completed_at = datetime.utcnow()

            action_item.updated_at = datetime.utcnow()

            # Update tags if provided
            if "tags" in data:
                # Clear existing tags
                action_item.tags.clear()

                # Add new tags
                for tag_id in data["tags"]:
                    tag = session.query(Tag).filter(Tag.id == tag_id).first()
                    if tag:
                        action_item.tags.append(tag)

            session.commit()
            session.refresh(action_item)

            if own_session:
                session.close()

            return action_item
        except Exception as e:
            logger.error(f"Error updating action item: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return None

    def delete_action_item(self, action_item_id: int) -> bool:
        """Delete an action item."""
        try:
            session = self._get_session()
            own_session = not self.session

            action_item = (
                session.query(ActionItem)
                .filter(ActionItem.id == action_item_id)
                .first()
            )
            if not action_item:
                if own_session:
                    session.close()
                return False

            session.delete(action_item)
            session.commit()

            if own_session:
                session.close()

            return True
        except Exception as e:
            logger.error(f"Error deleting action item: {e}")
            if "session" in locals() and own_session:
                session.rollback()
                session.close()
            return False

    def get_action_item_stats(self, team_ids: List[int]) -> Dict[str, Any]:
        """Get action item statistics for teams."""
        stats = {
            "total": 0,
            "completed": 0,
            "in_progress": 0,
            "not_started": 0,
            "blocked": 0,
            "by_priority": {},
            "by_user": {},
            "recent_completed": [],
            "approaching_deadline": [],
        }

        try:
            session = self._get_session()

            from core.models.meeting import Meeting

            # Base query for action items in these teams
            base_query = (
                session.query(ActionItem)
                .join(Meeting, Meeting.id == ActionItem.meeting_id)
                .filter(Meeting.team_id.in_(team_ids))
            )

            # Total count
            stats["total"] = base_query.count()

            # Status counts
            status_counts = (
                base_query.group_by(ActionItem.status)
                .with_entities(ActionItem.status, func.count(ActionItem.id))
                .all()
            )

            for status, count in status_counts:
                status_name = status.value if status else "unknown"
                stats[status_name] = count

            # Priority counts
            priority_counts = (
                base_query.group_by(ActionItem.priority)
                .with_entities(ActionItem.priority, func.count(ActionItem.id))
                .all()
            )

            for priority, count in priority_counts:
                priority_name = priority.value if priority else "unknown"
                stats["by_priority"][priority_name] = count

            # User counts (top 5)
            user_counts = (
                base_query.filter(ActionItem.assigned_to.isnot(None))
                .group_by(ActionItem.assigned_to)
                .with_entities(ActionItem.assigned_to, func.count(ActionItem.id))
                .order_by(desc(func.count(ActionItem.id)))
                .limit(5)
                .all()
            )

            for user_id, count in user_counts:
                user = session.query(User).filter(User.id == user_id).first()
                user_name = user.full_name if user else f"User {user_id}"
                stats["by_user"][user_name] = count

            # Recent completed items (last 5)
            recent_completed = (
                base_query.filter(ActionItem.status == ActionItemStatus.COMPLETED)
                .order_by(desc(ActionItem.completed_at))
                .limit(5)
                .all()
            )

            stats["recent_completed"] = [
                {
                    "id": item.id,
                    "description": item.description,
                    "completed_at": (
                        item.completed_at.isoformat() if item.completed_at else None
                    ),
                    "assigned_to": (
                        item.assigned_user.full_name if item.assigned_user else None
                    ),
                }
                for item in recent_completed
            ]

            # Approaching deadline (next 5 days, not completed)
            from datetime import datetime, timedelta

            approaching = (
                base_query.filter(
                    ActionItem.status != ActionItemStatus.COMPLETED,
                    ActionItem.deadline.isnot(None),
                    ActionItem.deadline <= datetime.utcnow() + timedelta(days=5),
                )
                .order_by(ActionItem.deadline)
                .limit(5)
                .all()
            )

            stats["approaching_deadline"] = [
                {
                    "id": item.id,
                    "description": item.description,
                    "deadline": item.deadline.isoformat() if item.deadline else None,
                    "assigned_to": (
                        item.assigned_user.full_name if item.assigned_user else None
                    ),
                    "priority": item.priority.value if item.priority else None,
                }
                for item in approaching
            ]

            if not self.session:
                session.close()

            return stats
        except Exception as e:
            logger.error(f"Error getting action item stats: {e}")
            return stats
