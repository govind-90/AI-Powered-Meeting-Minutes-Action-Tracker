"""
Team model for the AI Meeting Minutes Tracker.
Handles team information and membership.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from core.database.connection import Base
from core.models.base import user_team


class Team(Base):
    """Team model for workspaces and member management."""

    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"))
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(255), nullable=True)

    # Relationships using string references to avoid circular imports
    members = relationship("User", secondary=user_team, back_populates="teams")
    meetings = relationship("Meeting", back_populates="team")

    def to_dict(self):
        """Convert team to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_by": self.created_by,
            "is_active": self.is_active,
            "avatar_url": self.avatar_url,
            "member_count": len(self.members) if self.members else 0,
        }

    def __repr__(self):
        return f"<Team {self.name}>"
