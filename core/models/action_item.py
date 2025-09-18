"""
ActionItem model for the AI Meeting Minutes Tracker.
Stores action items and tasks extracted from meetings.
"""

import enum
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    Enum,
    Float,
    Table,
    Boolean,
)
from sqlalchemy.orm import relationship
from core.database.connection import Base


class ActionItemStatus(enum.Enum):
    """Action item status enumeration."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    DEFERRED = "deferred"
    CANCELLED = "cancelled"


class ActionItemPriority(enum.Enum):
    """Action item priority enumeration."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# Association table for action item tags
action_item_tag = Table(
    "action_item_tag",
    Base.metadata,
    Column(
        "action_item_id",
        Integer,
        ForeignKey("action_items.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    ),
)


class Tag(Base):
    """Tag model for categorizing action items."""

    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False, unique=True)
    color = Column(String(20), nullable=True)

    # Relationships
    action_items = relationship(
        "ActionItem", secondary=action_item_tag, back_populates="tags"
    )

    def __repr__(self):
        return f"<Tag {self.name}>"


class ActionItem(Base):
    """Action item model for tasks and follow-ups."""

    __tablename__ = "action_items"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(Text, nullable=False)
    status = Column(Enum(ActionItemStatus), default=ActionItemStatus.NOT_STARTED)
    priority = Column(Enum(ActionItemPriority), default=ActionItemPriority.MEDIUM)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deadline = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    context = Column(Text, nullable=True)  # Relevant part of transcript
    confidence = Column(Float, nullable=True)  # Extraction confidence
    estimated_hours = Column(Float, nullable=True)
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String(100), nullable=True)

    # Relationships
    meeting = relationship("Meeting", back_populates="action_items")
    assigned_user = relationship("User", back_populates="action_items")
    tags = relationship("Tag", secondary=action_item_tag, back_populates="action_items")

    def to_dict(self):
        """Convert action item to dictionary representation."""
        return {
            "id": self.id,
            "description": self.description,
            "status": self.status.value if self.status else None,
            "priority": self.priority.value if self.priority else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
            "meeting_id": self.meeting_id,
            "assigned_to": self.assigned_to,
            "assigned_user": (
                self.assigned_user.full_name if self.assigned_user else None
            ),
            "context": self.context,
            "confidence": self.confidence,
            "estimated_hours": self.estimated_hours,
            "is_recurring": self.is_recurring,
            "tags": [tag.name for tag in self.tags] if self.tags else [],
        }

    def __repr__(self):
        return f"<ActionItem {self.id}: {self.description[:30]}>"
