"""
Meeting History page for the AI Meeting Minutes Tracker.
Displays past meetings and details of individual meetings.
"""

import streamlit as st
from datetime import datetime
import logging
from typing import Dict, Any, List, Optional

from ui.utils.session_manager import SessionManager
from core.database.repositories.meeting_repository import MeetingRepository
from core.models.meeting import MeetingStatus

# Initialize services
logger = logging.getLogger(__name__)
session_manager = SessionManager()
meeting_repository = MeetingRepository()


def render_page():
    """Render the meeting history page."""
    st.title("Meeting History")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams for selection
    user_teams = session_manager.get_user_teams()
    team_ids = [team.get("id") for team in user_teams]

    # Check if a specific meeting is selected
    if "selected_meeting_id" in st.session_state:
        render_meeting_details(st.session_state.selected_meeting_id)
    else:
        render_meetings_list(user.get("id"), team_ids)


def render_meetings_list(user_id: int, team_ids: List[int]):
    """Render the list of meetings."""
    st.header("Recent Meetings")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        filter_team = st.multiselect(
            "Filter by Team",
            options=team_ids,
            default=team_ids,
            format_func=lambda x: get_team_name(x),
        )

    with col2:
        filter_status = st.multiselect(
            "Filter by Status",
            options=[status.value for status in MeetingStatus],
            default=[MeetingStatus.COMPLETED.value],
        )

    with col3:
        search_query = st.text_input("Search", placeholder="Enter keywords...")

    # Apply filters
    filtered_team_ids = filter_team if filter_team else team_ids

    # Get meetings (apply search if provided)
    if search_query:
        meetings = meeting_repository.search_meetings(search_query, filtered_team_ids)
    else:
        meetings = meeting_repository.get_recent_meetings(filtered_team_ids)

    # Display meetings
    if not meetings:
        st.info("No meetings found matching your criteria.")
        return

    # Render each meeting as a card
    for meeting in meetings:
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                st.markdown(f"### {meeting.title}")
                st.markdown(f"*{meeting.description}*" if meeting.description else "")

                # Format date
                if meeting.start_time:
                    date_str = meeting.start_time.strftime("%B %d, %Y")
                    time_str = meeting.start_time.strftime("%I:%M %p")
                    st.markdown(f"**Date:** {date_str} at {time_str}")

                # Show duration
                if meeting.duration_minutes:
                    st.markdown(f"**Duration:** {meeting.duration_minutes} minutes")

            with col2:
                # Show status
                status_color = {
                    MeetingStatus.SCHEDULED.value: "blue",
                    MeetingStatus.IN_PROGRESS.value: "orange",
                    MeetingStatus.COMPLETED.value: "green",
                    MeetingStatus.CANCELLED.value: "red",
                    MeetingStatus.DRAFT.value: "gray",
                }.get(
                    (
                        meeting.status.value
                        if meeting.status
                        else MeetingStatus.COMPLETED.value
                    ),
                    "gray",
                )

                st.markdown(
                    f"<div style='padding:5px 10px; background-color:{status_color}25; "
                    f"border-left:4px solid {status_color}; border-radius:4px;'>"
                    f"<span style='color:{status_color};font-weight:bold;'>"
                    f"{meeting.status.value.upper() if meeting.status else 'UNKNOWN'}</span></div>",
                    unsafe_allow_html=True,
                )

                # Show team
                team_name = get_team_name(meeting.team_id)
                st.markdown(f"**Team:** {team_name}")

            with col3:
                # Action buttons
                if st.button("View", key=f"view_{meeting.id}"):
                    st.session_state.selected_meeting_id = meeting.id
                    st.rerun()

            st.markdown("---")


def render_meeting_details(meeting_id: int):
    """Render details of a specific meeting."""
    meeting = meeting_repository.get_by_id(meeting_id)

    if not meeting:
        st.error("Meeting not found.")
        if st.button("Back to Meetings List"):
            del st.session_state.selected_meeting_id
            st.rerun()
        return

    # Back button
    if st.button("← Back to Meetings List"):
        del st.session_state.selected_meeting_id
        st.rerun()

    # Meeting header
    st.title(meeting.title)

    # Meeting metadata
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**Team:** {get_team_name(meeting.team_id)}")
        st.markdown(
            f"**Type:** {meeting.meeting_type.value if meeting.meeting_type else 'Regular'}"
        )

        if meeting.start_time:
            date_str = meeting.start_time.strftime("%B %d, %Y")
            time_str = meeting.start_time.strftime("%I:%M %p")
            st.markdown(f"**Date:** {date_str}")
            st.markdown(f"**Time:** {time_str}")

    with col2:
        # Show status
        status_color = {
            MeetingStatus.SCHEDULED.value: "blue",
            MeetingStatus.IN_PROGRESS.value: "orange",
            MeetingStatus.COMPLETED.value: "green",
            MeetingStatus.CANCELLED.value: "red",
            MeetingStatus.DRAFT.value: "gray",
        }.get(
            meeting.status.value if meeting.status else MeetingStatus.COMPLETED.value,
            "gray",
        )

        st.markdown(
            f"<div style='padding:8px 15px; background-color:{status_color}25; "
            f"border-left:4px solid {status_color}; border-radius:4px; margin-bottom:10px;'>"
            f"<span style='color:{status_color};font-weight:bold;font-size:1.1em;'>"
            f"{meeting.status.value.upper() if meeting.status else 'UNKNOWN'}</span></div>",
            unsafe_allow_html=True,
        )

        st.markdown(f"**Duration:** {meeting.duration_minutes} minutes")
        st.markdown(
            f"**Created by:** {meeting.creator.full_name if meeting.creator else 'Unknown'}"
        )

    st.markdown("---")

    # Meeting content sections
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Summary", "Transcript", "Action Items", "Participants"]
    )

    with tab1:
        st.header("Meeting Summary")
        if meeting.summary:
            st.markdown(meeting.summary)
        else:
            st.info("No summary available for this meeting.")

    with tab2:
        st.header("Transcript")
        if meeting.transcript:
            with st.expander("Full Transcript", expanded=True):
                st.text_area("", meeting.transcript, height=400, disabled=True)
        else:
            st.info("No transcript available for this meeting.")

    with tab3:
        st.header("Action Items")

        if meeting.action_items:
            for item in meeting.action_items:
                status_color = {
                    ActionItemStatus.COMPLETED.value: "green",
                    ActionItemStatus.IN_PROGRESS.value: "blue",
                    ActionItemStatus.NOT_STARTED.value: "orange",
                    ActionItemStatus.BLOCKED.value: "red",
                    ActionItemStatus.CANCELLED.value: "gray",
                }.get(item.status.value, "gray")

                with st.container():
                    st.markdown(
                        f"<div style='padding:10px; border-left:4px solid {status_color}; "
                        f"margin:5px 0; background-color:{status_color}15;'>"
                        f"<strong>{item.description}</strong><br>"
                        f"Assigned to: {item.assigned_user.full_name if item.assigned_user else 'Unassigned'}<br>"
                        f"Status: <span style='color:{status_color}'>{item.status.value}</span><br>"
                        f"Due: {item.deadline.strftime('%Y-%m-%d') if item.deadline else 'No deadline'}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No action items recorded for this meeting.")

    with tab4:
        st.header("Participants")

        if meeting.participants:
            for participant in meeting.participants:
                st.markdown(f"- **{participant.name}**")
        else:
            st.info("No participants recorded for this meeting.")


def get_team_name(team_id: int) -> str:
    """Get team name from team ID."""
    # In a real implementation, this would lookup the team name
    # For now, return a placeholder
    return f"Team {team_id}"
