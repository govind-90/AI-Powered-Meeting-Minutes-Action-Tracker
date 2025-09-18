"""
Decision model for the AI Meeting Minutes Tracker.
Stores decisions made during meetings.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Text, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from core.database.connection import Base


class Decision(Base):
    """Decision model for storing meeting decisions."""

    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id", ondelete="CASCADE"))
    description = Column(Text, nullable=False)
    context = Column(Text, nullable=True)  # Relevant part of transcript
    timestamp = Column(DateTime, nullable=True)  # When in the meeting was this decided
    created_at = Column(DateTime, default=datetime.utcnow)
    confidence = Column(Float, nullable=True)  # Extraction confidence

    # Relationships
    meeting = relationship("Meeting", back_populates="decisions")

    def to_dict(self):
        """Convert decision to dictionary representation."""
        return {
            "id": self.id,
            "meeting_id": self.meeting_id,
            "description": self.description,
            "context": self.context,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "confidence": self.confidence,
        }

    def __repr__(self):
        return f"<Decision {self.id}: {self.description[:30]}>"
