"""
Repository for team-related database operations.
Handles team CRUD operations and member management.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from core.models.team import Team
from core.models.user import User


class TeamRepository:
    """Repository for team-related database operations."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, team_id: int) -> Optional[Team]:
        """Get team by ID."""
        return self.session.query(Team).filter(Team.id == team_id).first()

    def get_by_name(self, name: str) -> Optional[Team]:
        """Get team by name."""
        return self.session.query(Team).filter(Team.name == name).first()

    def create_team(self, name: str, created_by: int, description: str = None) -> Team:
        """Create a new team."""
        team = Team(
            name=name, description=description, created_by=created_by, is_active=True
        )
        self.session.add(team)
        self.session.commit()
        self.session.refresh(team)

        # Add creator as a member
        creator = self.session.query(User).filter(User.id == created_by).first()
        if creator:
            self.add_member(team.id, creator.id)

        return team

    def update_team(self, team_id: int, **kwargs) -> Optional[Team]:
        """Update team information."""
        team = self.get_by_id(team_id)
        if not team:
            return None

        # Update fields
        for key, value in kwargs.items():
            if hasattr(team, key):
                setattr(team, key, value)

        self.session.commit()
        self.session.refresh(team)
        return team

    def delete_team(self, team_id: int) -> bool:
        """Delete a team."""
        team = self.get_by_id(team_id)
        if not team:
            return False

        self.session.delete(team)
        self.session.commit()
        return True

    def get_all_teams(self, skip: int = 0, limit: int = 100) -> List[Team]:
        """Get all teams with pagination."""
        return self.session.query(Team).offset(skip).limit(limit).all()

    def get_by_user(self, user_id: int) -> List[Team]:
        """Get all teams a user is a member of."""
        return self.session.query(Team).filter(Team.members.any(id=user_id)).all()

    def add_member(self, team_id: int, user_id: int) -> bool:
        """Add a user to a team."""
        team = self.get_by_id(team_id)
        user = self.session.query(User).filter(User.id == user_id).first()

        if not team or not user:
            return False

        if user not in team.members:
            team.members.append(user)
            self.session.commit()

        return True

    def remove_member(self, team_id: int, user_id: int) -> bool:
        """Remove a user from a team."""
        team = self.get_by_id(team_id)
        user = self.session.query(User).filter(User.id == user_id).first()

        if not team or not user:
            return False

        if user in team.members:
            team.members.remove(user)
            self.session.commit()

        return True

    def get_members(self, team_id: int) -> List[User]:
        """Get all members of a team."""
        team = self.get_by_id(team_id)
        if not team:
            return []

        return team.members

    def get_member_count(self, team_id: int) -> int:
        """Get number of members in a team."""
        team = self.get_by_id(team_id)
        if not team:
            return 0

        return len(team.members)
