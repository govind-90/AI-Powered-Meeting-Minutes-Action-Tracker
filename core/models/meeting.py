"""
Meeting model for the AI Meeting Minutes Tracker.
Stores meeting information, transcripts, and summaries.
"""

import enum
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum, Float
from sqlalchemy.orm import relationship
from core.database.connection import Base


class MeetingType(enum.Enum):
    """Meeting type enumeration."""

    REGULAR = "regular"
    STANDUP = "standup"
    ONE_ON_ONE = "one_on_one"
    REVIEW = "review"
    PLANNING = "planning"
    RETROSPECTIVE = "retrospective"
    CLIENT = "client"
    INTERVIEW = "interview"
    TRAINING = "training"
    OTHER = "other"


class MeetingStatus(enum.Enum):
    """Meeting status enumeration."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DRAFT = "draft"


class Meeting(Base):
    """Meeting model for storing meeting data."""

    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    meeting_type = Column(Enum(MeetingType), default=MeetingType.REGULAR)
    status = Column(Enum(MeetingStatus), default=MeetingStatus.COMPLETED)
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    transcript = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    file_path = Column(String(255), nullable=True)
    file_type = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    agenda = Column(Text, nullable=True)
    recording_url = Column(String(255), nullable=True)
    transcript_vector = Column(Text, nullable=True)  # JSON string of embedding vector
    summary_vector = Column(Text, nullable=True)  # JSON string of embedding vector
    evaluation_score = Column(Float, nullable=True)

    # Relationships
    creator = relationship("User", back_populates="meetings")
    team = relationship("Team", back_populates="meetings")
    participants = relationship(
        "Participant", back_populates="meeting", cascade="all, delete-orphan"
    )
    action_items = relationship(
        "ActionItem", back_populates="meeting", cascade="all, delete-orphan"
    )
    decisions = relationship(
        "Decision", back_populates="meeting", cascade="all, delete-orphan"
    )

    def to_dict(self):
        """Convert meeting to dictionary representation."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "meeting_type": self.meeting_type.value if self.meeting_type else None,
            "status": self.status.value if self.status else None,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_minutes": self.duration_minutes,
            "file_type": self.file_type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "creator_id": self.creator_id,
            "team_id": self.team_id,
            "has_transcript": bool(self.transcript),
            "has_summary": bool(self.summary),
            "participant_count": len(self.participants) if self.participants else 0,
            "action_item_count": len(self.action_items) if self.action_items else 0,
            "decision_count": len(self.decisions) if self.decisions else 0,
            "evaluation_score": self.evaluation_score,
        }

    def __repr__(self):
        return f"<Meeting {self.title}>"
