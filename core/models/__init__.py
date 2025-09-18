"""
Model imports for the AI Meeting Minutes Tracker.
Ensures all models are imported in the correct order to avoid circular dependencies.
"""

from core.database.connection import Base
from core.models.base import user_team
from core.models.user import User, UserRole
from core.models.team import Team
from core.models.meeting import Meeting, MeetingType
from core.models.participant import Participant
from core.models.action_item import (
    ActionItem,
    ActionItemStatus,
    ActionItemPriority,
    Tag,
)
from core.models.decision import Decision

# This ensures all models are registered with the Base metadata
__all__ = [
    "Base",
    "User",
    "UserRole",
    "Team",
    "Meeting",
    "MeetingType",
    "Participant",
    "ActionItem",
    "ActionItemStatus",
    "ActionItemPriority",
    "Tag",
    "Decision",
]
