"""
Session management utilities for the AI Meeting Tracker application.
Handles user session state and authentication tracking.
"""

import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, Any, Optional


class SessionManager:
    """Manages user sessions and authentication state."""

    def initialize_session(self):
        """Initialize session state variables."""
        if "authenticated" not in st.session_state:
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.login_time = None
            st.session_state.session_expiry = None
            st.session_state.current_page = "Dashboard"
            st.session_state.app_version = "1.0.0"

    def is_authenticated(self) -> bool:
        """Check if user is authenticated and session is valid."""
        if not st.session_state.get("authenticated", False):
            return False

        # Check session expiry
        if st.session_state.get("session_expiry"):
            if datetime.now() > st.session_state.session_expiry:
                self.logout_user()
                return False

        return True

    def login_user(self, user: Dict[str, Any]):
        """
        Set user as authenticated.

        Args:
            user: User data dictionary
        """
        from config.settings import get_settings

        settings = get_settings()

        st.session_state.authenticated = True
        st.session_state.user = user
        st.session_state.login_time = datetime.now()
        st.session_state.session_expiry = datetime.now() + timedelta(
            seconds=settings.session_timeout
        )

    def logout_user(self):
        """Log out current user by clearing session state."""
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.login_time = None
        st.session_state.session_expiry = None

    def refresh_session(self):
        """Refresh session expiry time."""
        if self.is_authenticated():
            from config.settings import get_settings

            settings = get_settings()

            st.session_state.session_expiry = datetime.now() + timedelta(
                seconds=settings.session_timeout
            )

    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Get current authenticated user data."""
        if self.is_authenticated():
            return st.session_state.user
        return None

    def get_user_teams(self) -> list:
        """Get teams for the current user."""
        # This would be replaced with actual team data from database
        user = self.get_current_user()
        if not user:
            return []

        # For now, return mock data
        return [{"id": 1, "name": "Demo Team"}]

    def get_session_info(self) -> Dict[str, Any]:
        """Get information about the current session."""
        return {
            "authenticated": st.session_state.get("authenticated", False),
            "login_time": st.session_state.get("login_time"),
            "session_expiry": st.session_state.get("session_expiry"),
            "current_page": st.session_state.get("current_page", "Dashboard"),
            "user_id": (
                st.session_state.get("user", {}).get("id")
                if st.session_state.get("user")
                else None
            ),
        }
