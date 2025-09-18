"""
Authentication service for the AI Meeting Tracker application.
Handles user authentication and registration logic.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from core.models.user import User, UserRole
from core.database.connection import get_session
from config.settings import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class AuthenticationService:
    """Handles user authentication logic."""

    def authenticate_user(
        self, username: str, password: str
    ) -> Optional[Dict[str, Any]]:
        """
        Authenticate a user with username and password.

        Args:
            username: User's username
            password: User's password

        Returns:
            User object as dictionary if authenticated, None otherwise
        """
        try:
            session = next(get_session())
            try:
                # Find user by username
                user = session.query(User).filter(User.username == username).first()

                if not user:
                    logger.info(f"Authentication failed: User {username} not found")
                    return None

                # Check if account is locked
                if user.locked_until and user.locked_until > datetime.utcnow():
                    logger.warning(
                        f"Authentication failed: Account {username} is locked"
                    )
                    return None

                # Check if user is active
                if not user.is_active:
                    logger.warning(
                        f"Authentication failed: Account {username} is inactive"
                    )
                    return None

                # Verify password
                if not user.verify_password(password):
                    # Record failed login attempt
                    user.login_attempts += 1

                    # Lock account if too many failed attempts
                    if user.login_attempts >= settings.max_login_attempts:
                        user.locked_until = datetime.utcnow() + timedelta(
                            seconds=settings.lockout_duration
                        )
                        logger.warning(
                            f"Account {username} locked due to too many failed attempts"
                        )

                    session.commit()
                    logger.info(
                        f"Authentication failed: Invalid password for {username}"
                    )
                    return None

                # Authentication successful - update login timestamp and reset attempts
                user.last_login = datetime.utcnow()
                user.login_attempts = 0
                user.locked_until = None
                session.commit()

                # Return user data as dictionary
                return user.to_dict()

            finally:
                session.close()

        except SQLAlchemyError as e:
            logger.error(f"Database error during authentication: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            return None

    def create_user(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str,
        role: UserRole = UserRole.MEMBER,
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new user.

        Args:
            username: Username for the new user
            email: Email address for the new user
            password: Password for the new user
            full_name: Full name of the new user
            role: User role (defaults to MEMBER)

        Returns:
            User object as dictionary if created successfully, None otherwise
        """
        try:
            session = next(get_session())
            try:
                # Check if username already exists
                if session.query(User).filter(User.username == username).first():
                    logger.warning(
                        f"User creation failed: Username {username} already exists"
                    )
                    return None

                # Check if email already exists
                if session.query(User).filter(User.email == email).first():
                    logger.warning(
                        f"User creation failed: Email {email} already exists"
                    )
                    return None

                # Create new user
                user = User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    role=role,
                    is_active=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )

                # Set password
                user.set_password(password)

                # Add to database
                session.add(user)
                session.commit()
                session.refresh(user)

                logger.info(f"User {username} created successfully")
                return user.to_dict()

            except SQLAlchemyError as e:
                session.rollback()
                logger.error(f"Database error during user creation: {e}")
                return None
            finally:
                session.close()

        except Exception as e:
            logger.error(f"Unexpected error during user creation: {e}")
            return None

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify a token and return the associated user.

        Args:
            token: Authentication token

        Returns:
            User object as dictionary if token is valid, None otherwise
        """
        # This is a placeholder for future token-based authentication
        # Implement JWT validation or other token mechanisms here
        return None

    def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> bool:
        """
        Change a user's password.

        Args:
            user_id: ID of the user
            current_password: Current password for verification
            new_password: New password to set

        Returns:
            True if password was changed successfully, False otherwise
        """
        try:
            session = next(get_session())
            try:
                user = session.query(User).filter(User.id == user_id).first()

                if not user:
                    logger.warning(
                        f"Password change failed: User ID {user_id} not found"
                    )
                    return False

                # Verify current password
                if not user.verify_password(current_password):
                    logger.warning(
                        f"Password change failed: Incorrect current password for user {user.username}"
                    )
                    return False

                # Set new password
                user.set_password(new_password)
                user.updated_at = datetime.utcnow()
                session.commit()

                logger.info(f"Password changed successfully for user {user.username}")
                return True

            finally:
                session.close()

        except Exception as e:
            logger.error(f"Error during password change: {e}")
            return False
