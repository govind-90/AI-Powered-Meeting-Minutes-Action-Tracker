"""
Repository for user-related database operations.
Handles user CRUD operations and queries.
"""

from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from core.models.user import User, UserRole


class UserRepository:
    """Repository for user-related database operations."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.session.query(User).filter(User.id == user_id).first()

    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        return self.session.query(User).filter(User.username == username).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.session.query(User).filter(User.email == email).first()

    def create_user(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str,
        role: UserRole = UserRole.MEMBER,
    ) -> User:
        """Create a new user."""
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            role=role,
            is_active=True,
        )
        user.set_password(password)
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def update_user(self, user_id: int, **kwargs) -> Optional[User]:
        """Update user information."""
        user = self.get_by_id(user_id)
        if not user:
            return None

        # Update fields
        for key, value in kwargs.items():
            if hasattr(user, key):
                if key == "password":
                    user.set_password(value)
                else:
                    setattr(user, key, value)

        self.session.commit()
        self.session.refresh(user)
        return user

    def delete_user(self, user_id: int) -> bool:
        """Delete a user."""
        user = self.get_by_id(user_id)
        if not user:
            return False

        self.session.delete(user)
        self.session.commit()
        return True

    def get_all_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all users with pagination."""
        return self.session.query(User).offset(skip).limit(limit).all()

    def get_by_team(self, team_id: int) -> List[User]:
        """Get all users in a team."""
        return self.session.query(User).filter(User.teams.any(id=team_id)).all()

    def record_login(self, user_id: int) -> None:
        """Record user login time."""
        user = self.get_by_id(user_id)
        if user:
            user.last_login = datetime.utcnow()
            user.login_attempts = 0
            user.locked_until = None
            self.session.commit()

    def record_failed_login(self, username: str) -> Optional[datetime]:
        """Record failed login attempt and check if account should be locked."""
        user = self.get_by_username(username)
        if not user:
            return None

        user.login_attempts += 1
        if user.login_attempts >= 5:  # Max login attempts from settings
            # Lock account for 15 minutes (from settings)
            lockout_time = datetime.utcnow() + timedelta(minutes=15)
            user.locked_until = lockout_time
            self.session.commit()
            return lockout_time
        else:
            self.session.commit()
            return None

    def is_account_locked(self, username: str) -> bool:
        """Check if account is locked."""
        user = self.get_by_username(username)
        if not user:
            return False

        if user.locked_until and user.locked_until > datetime.utcnow():
            return True
        elif user.locked_until:
            # Reset lock if it has expired
            user.locked_until = None
            user.login_attempts = 0
            self.session.commit()

        return False

    def change_password(self, user_id: int, new_password: str) -> bool:
        """Change user password."""
        user = self.get_by_id(user_id)
        if not user:
            return False

        user.set_password(new_password)
        self.session.commit()
        return True
