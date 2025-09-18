"""
Live Meeting page for the AI Meeting Minutes Tracker.
Handles real-time meeting transcription and processing.
"""

import streamlit as st
import time
from datetime import datetime, timedelta
import asyncio
import logging
import json
from typing import Dict, Any, List

from ui.utils.session_manager import SessionManager
from config.settings import get_settings
from agents.base_agent import agent_manager
from core.models.meeting import MeetingType

# Initialize services and settings
settings = get_settings()
logger = logging.getLogger(__name__)
session_manager = SessionManager()


def render_page():
    """Render the live meeting page."""
    st.title("Live Meeting")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams for selection
    user_teams = session_manager.get_user_teams()

    # Meeting setup section
    st.header("Meeting Setup")

    with st.form("meeting_setup_form"):
        st.subheader("Meeting Details")

        # Basic meeting information
        title = st.text_input("Meeting Title", value="Live Meeting")

        col1, col2 = st.columns(2)
        with col1:
            meeting_type = st.selectbox(
                "Meeting Type", options=[t.value for t in MeetingType]
            )
        with col2:
            expected_duration = st.slider("Expected Duration (minutes)", 5, 120, 30, 5)

        # Team selection
        team_id = (
            st.selectbox(
                "Team",
                options=[team["id"] for team in user_teams],
                format_func=lambda x: next(
                    (team["name"] for team in user_teams if team["id"] == x), "Unknown"
                ),
            )
            if user_teams
            else None
        )

        # Participants
        participants_input = st.text_input(
            "Participants (comma-separated names)", value=f"{user.get('full_name', '')}"
        )

        # Additional metadata
        agenda = st.text_area("Meeting Agenda (optional)")

        # Start button
        start_button = st.form_submit_button("Start Meeting")

        if start_button:
            if not team_id:
                st.error("Please select a team.")
                return

            # Store meeting details in session state
            st.session_state.live_meeting = {
                "title": title,
                "meeting_type": meeting_type,
                "start_time": datetime.now().isoformat(),
                "expected_duration": expected_duration,
                "team_id": team_id,
                "user_id": user.get("id"),
                "participants": [
                    name.strip()
                    for name in participants_input.split(",")
                    if name.strip()
                ],
                "agenda": agenda,
                "active": True,
                "transcript": "",
                "transcript_chunks": [],
            }

            # Trigger page refresh to show meeting interface
            st.rerun()

    # Check if a meeting is active
    if "live_meeting" in st.session_state and st.session_state.live_meeting.get(
        "active", False
    ):
        render_active_meeting(st.session_state.live_meeting)
    else:
        render_meeting_options()


def render_active_meeting(meeting_data: Dict[str, Any]):
    """Render the active meeting interface."""
    st.header(f"Active Meeting: {meeting_data['title']}")

    # Display meeting info
    start_time = datetime.fromisoformat(meeting_data["start_time"])
    current_time = datetime.now()
    elapsed = current_time - start_time
    elapsed_minutes = int(elapsed.total_seconds() / 60)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Elapsed Time", f"{elapsed_minutes} min")
    with col2:
        st.metric("Participants", len(meeting_data["participants"]))
    with col3:
        st.metric("Expected Duration", f"{meeting_data['expected_duration']} min")

    # Meeting controls
    st.markdown("### Meeting Controls")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("End Meeting", use_container_width=True):
            end_meeting()
            st.rerun()

    with col2:
        if st.button("Pause/Resume Recording", use_container_width=True):
            # Toggle recording state
            meeting_data["paused"] = not meeting_data.get("paused", False)
            st.rerun()

    # Display recording status
    if meeting_data.get("paused", False):
        st.warning("Recording is paused")
    else:
        st.success("Recording in progress")

    # Mock audio input
    st.markdown("### Microphone Input")

    # Mock audio visualization
    audio_chart_placeholder = st.empty()

    # This would be replaced with actual audio input
    with audio_chart_placeholder.container():
        mock_audio_visualization()

    # Transcript area
    st.markdown("### Live Transcript")

    transcript_container = st.container()

    # Mock incoming transcript
    if not meeting_data.get("paused", False):
        # Add transcript chunks (would be replaced with actual transcription)
        if "transcript_chunks" not in meeting_data:
            meeting_data["transcript_chunks"] = []

        if "last_update_time" not in meeting_data or (
            time.time() - meeting_data["last_update_time"] > 5
        ):
            # Add a new chunk every 5 seconds
            meeting_data["transcript_chunks"].append(
                {
                    "speaker": "Speaker "
                    + str(len(meeting_data["transcript_chunks"]) % 3 + 1),
                    "text": get_mock_text(),
                    "timestamp": datetime.now().isoformat(),
                }
            )
            meeting_data["last_update_time"] = time.time()

    with transcript_container:
        if "transcript_chunks" in meeting_data and meeting_data["transcript_chunks"]:
            for chunk in meeting_data["transcript_chunks"]:
                st.markdown(f"**{chunk['speaker']}**: {chunk['text']}")
        else:
            st.info("Transcript will appear here when the meeting starts...")

    # Live insights
    if (
        "transcript_chunks" in meeting_data
        and len(meeting_data["transcript_chunks"]) >= 3
    ):
        with st.expander("Live Insights", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### Key Points")
                st.markdown("- Discussion about project timeline")
                st.markdown("- Need to update documentation")
                st.markdown("- Questions about resource allocation")

            with col2:
                st.markdown("#### Potential Action Items")
                st.markdown("- John to update the project timeline")
                st.markdown("- Sarah will review documentation")
                st.markdown("- Team to discuss resource needs next meeting")


def render_meeting_options():
    """Render meeting options when no active meeting."""
    st.markdown(
        """
    ### Ready to start a new meeting?
    
    You can choose from the following options:
    
    1. **Start a new meeting** - Set up details and begin recording
    2. **Join an existing Zoom meeting** - Connect to an ongoing call
    3. **Schedule a meeting** - Plan a future meeting
    
    Use the form above to set up and start your meeting.
    """
    )

    # Mock integration options
    st.markdown("### Available Integrations")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
        #### Zoom
        Connect to your Zoom meetings
        """
        )
        st.button("Connect Zoom", key="zoom_connect", disabled=True)

    with col2:
        st.markdown(
            """
        #### Microsoft Teams
        Connect to Teams meetings
        """
        )
        st.button("Connect Teams", key="teams_connect", disabled=True)

    with col3:
        st.markdown(
            """
        #### Google Meet
        Connect to Google Meet
        """
        )
        st.button("Connect Meet", key="meet_connect", disabled=True)

    st.info(
        "Meeting integrations are coming soon. Currently, you can start a local meeting."
    )


def end_meeting():
    """End the current meeting and process the transcript."""
    if "live_meeting" not in st.session_state:
        return

    meeting_data = st.session_state.live_meeting

    # Compile transcript from chunks
    full_transcript = ""
    if "transcript_chunks" in meeting_data:
        for chunk in meeting_data["transcript_chunks"]:
            full_transcript += f"{chunk['speaker']}: {chunk['text']}\n\n"

    # Mock successful meeting end
    st.session_state.live_meeting["active"] = False
    st.session_state.live_meeting["end_time"] = datetime.now().isoformat()
    st.session_state.live_meeting["full_transcript"] = full_transcript

    # In a real implementation, this would:
    # 1. Save the meeting to database
    # 2. Process transcript for summary and action items
    # 3. Redirect to meeting details page


def mock_audio_visualization():
    """Create a mock audio level visualization."""
    import random
    import pandas as pd
    import numpy as np
    import plotly.graph_objects as go

    # Generate random audio levels
    time_points = list(range(50))
    audio_levels = [random.uniform(0, 1) for _ in range(50)]

    # Create sine wave pattern for realistic effect
    sine_wave = 0.5 + 0.3 * np.sin(np.linspace(0, 3 * np.pi, 50))
    audio_levels = sine_wave * np.array(audio_levels)

    # Create dataframe
    df = pd.DataFrame({"Time": time_points, "Level": audio_levels})

    # Create plot
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["Time"],
            y=df["Level"],
            mode="lines",
            name="Audio Level",
            line=dict(color="rgba(0, 128, 255, 0.8)", width=2),
        )
    )

    # Add fill
    fig.add_trace(
        go.Scatter(
            x=df["Time"],
            y=[0] * len(df["Time"]),
            mode="lines",
            line=dict(width=0),
            showlegend=False,
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["Time"],
            y=df["Level"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(0, 128, 255, 0.2)",
            showlegend=False,
        )
    )

    # Update layout
    fig.update_layout(
        height=100,
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
        yaxis=dict(showticklabels=False, showgrid=False, zeroline=False, range=[0, 1]),
        plot_bgcolor="rgba(0,0,0,0)",
    )

    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def get_mock_text() -> str:
    """Get a random piece of mock meeting text."""
    mock_texts = [
        "I think we should focus on delivering the core features before the deadline.",
        "Has anyone reviewed the latest documentation update?",
        "We need to discuss the resource allocation for next sprint.",
        "The client requested some changes to the dashboard design.",
        "I'm concerned about the timeline for the integration work.",
        "Let's schedule a follow-up meeting to discuss these issues in more detail.",
        "I can take responsibility for updating the test cases.",
        "Does anyone have questions about the deployment process?",
        "We should inform the stakeholders about this change in scope.",
        "The backend API is now ready for testing.",
    ]
    import random

    return random.choice(mock_texts)
