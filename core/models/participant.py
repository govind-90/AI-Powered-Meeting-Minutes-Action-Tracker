"""
Participant model for the AI Meeting Minutes Tracker.
Stores information about meeting attendees.
"""

from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Float
from sqlalchemy.orm import relationship
from core.database.connection import Base


class Participant(Base):
    """Participant model for meeting attendees."""

    __tablename__ = "participants"

    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id", ondelete="CASCADE"))
    user_id = Column(
        Integer, ForeignKey("users.id"), nullable=True
    )  # Nullable for external participants
    name = Column(String(100), nullable=False)  # Required even if user_id exists
    email = Column(String(100), nullable=True)
    is_present = Column(Boolean, default=True)
    role = Column(String(50), nullable=True)
    speaking_time = Column(Float, nullable=True)  # In minutes

    # Relationships
    meeting = relationship("Meeting", back_populates="participants")
    user = relationship("User")

    def to_dict(self):
        """Convert participant to dictionary representation."""
        return {
            "id": self.id,
            "meeting_id": self.meeting_id,
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "is_present": self.is_present,
            "role": self.role,
            "speaking_time": self.speaking_time,
        }

    def __repr__(self):
        return f"<Participant {self.name}>"
