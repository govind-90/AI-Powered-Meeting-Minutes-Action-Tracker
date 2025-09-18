"""
Base model configuration for the AI Meeting Minutes Tracker.
Handles common model configurations and relationships.
"""

from core.database.connection import Base

# Define association tables at module level to avoid circular imports
from sqlalchemy import Column, Integer, ForeignKey, Table

# Association table for many-to-many relationship between users and teams
user_team = Table(
    "user_team",
    Base.metadata,
    Column(
        "user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "team_id", Integer, ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    ),
)
