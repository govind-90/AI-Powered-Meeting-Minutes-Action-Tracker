"""
Sidebar component for the AI Meeting Tracker application.
Provides navigation and user information display.
"""

import streamlit as st
from datetime import datetime

from ui.utils.session_manager import SessionManager
from core.auth.authentication import AuthenticationService

# Initialize services
session_manager = SessionManager()
auth_service = AuthenticationService()


def render_sidebar():
    """Render the application sidebar with navigation and user info."""
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/meeting-room.png", width=80)
        st.title("AI Meeting Tracker")

        # User info section
        user = session_manager.get_current_user()
        if user:
            st.markdown(f"### Welcome, {user.get('full_name', 'User')}")
            st.markdown(f"**Role**: {user.get('role', 'Member')}")
            last_login = user.get("last_login")
            if last_login:
                st.markdown(f"**Last login**: {last_login[:10]}")

        st.markdown("---")

        # Navigation menu
        st.markdown("### Navigation")
        selected_page = None

        if st.sidebar.button("📊 Dashboard", use_container_width=True):
            selected_page = "Dashboard"
            st.session_state.current_page = "Dashboard"

        if st.sidebar.button("📤 Upload Meeting", use_container_width=True):
            selected_page = "Upload Meeting"
            st.session_state.current_page = "Upload Meeting"

        if st.sidebar.button("🎙️ Live Meeting", use_container_width=True):
            selected_page = "Live Meeting"
            st.session_state.current_page = "Live Meeting"

        if st.sidebar.button("📚 Meeting History", use_container_width=True):
            selected_page = "Meeting History"
            st.session_state.current_page = "Meeting History"

        if st.sidebar.button("✅ Action Items", use_container_width=True):
            selected_page = "Action Items"
            st.session_state.current_page = "Action Items"

        if st.sidebar.button("🔍 Search", use_container_width=True):
            selected_page = "Search"
            st.session_state.current_page = "Search"

        st.markdown("---")

        # Logout button
        if st.sidebar.button("🚪 Logout", use_container_width=True):
            session_manager.logout_user()
            st.rerun()

        st.markdown("---")

        # System status
        st.markdown("### System Status")
        st.markdown(f"**Version**: {st.session_state.get('app_version', '1.0.0')}")
        st.markdown(f"**Date**: {datetime.now().strftime('%Y-%m-%d')}")

        # Return the selected page or get from session state
        return selected_page or st.session_state.get("current_page", "Dashboard")
