"""
Upload page for the AI Meeting Minutes Tracker.
Handles file uploads and processing for meeting transcripts.
"""

import streamlit as st
import os
import tempfile
from datetime import datetime, timedelta
import asyncio
import logging
from typing import Dict, Any, List, BinaryIO

from ui.utils.session_manager import SessionManager
from config.settings import get_settings, Paths
from utils.file_utils import (
    is_audio_file,
    is_video_file,
    is_text_file,
    get_file_extension,
)
from services.meeting_service import get_meeting_service
from agents.base_agent import agent_manager
from core.models.meeting import MeetingType

# Initialize services and settings
settings = get_settings()
logger = logging.getLogger(__name__)
session_manager = SessionManager()
meeting_service = get_meeting_service()


def render_page():
    """Render the upload meeting page."""
    st.title("Upload Meeting")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams for selection
    user_teams = session_manager.get_user_teams()

    # Create tabs for different upload options
    tab1, tab2 = st.tabs(["File Upload", "Text Input"])

    with tab1:
        render_file_upload(user, user_teams)

    with tab2:
        render_text_input(user, user_teams)


def render_file_upload(user: Dict[str, Any], user_teams: List[Dict[str, Any]]):
    """Render the file upload section."""
    st.header("Upload Meeting File")
    st.markdown(
        """
    Upload an audio, video, or text file containing your meeting transcript.
    Supported formats:
    - Audio: mp3, wav, m4a, flac
    - Video: mp4, avi, mkv, mov
    - Text: txt, pdf, docx
    """
    )

    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=settings.allowed_audio_extensions
        + settings.allowed_video_extensions
        + settings.allowed_text_extensions,
        key="meeting_file_upload",
    )

    # Meeting metadata form
    with st.form("meeting_metadata_form"):
        st.subheader("Meeting Details")

        # Basic meeting information
        title = st.text_input("Meeting Title", value="Team Meeting")

        col1, col2 = st.columns(2)
        with col1:
            meeting_date = st.date_input("Meeting Date", value=datetime.now())
        with col2:
            meeting_time = st.time_input("Meeting Time", value=datetime.now().time())

        col1, col2 = st.columns(2)
        with col1:
            duration = st.number_input(
                "Duration (minutes)", min_value=1, value=30, step=5
            )
        with col2:
            meeting_type = st.selectbox(
                "Meeting Type", options=[t.value for t in MeetingType]
            )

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
        description = st.text_area("Meeting Description (optional)")

        # Submit button
        submit_button = st.form_submit_button("Process Meeting")

        if submit_button:
            if uploaded_file is None:
                st.error("Please upload a file first.")
                return

            if not team_id:
                st.error("Please select a team.")
                return

            # Save uploaded file to temp directory
            with st.spinner("Processing uploaded file..."):
                # Process the uploaded file
                result = process_uploaded_file(
                    uploaded_file=uploaded_file,
                    user_id=user.get("id"),
                    team_id=team_id,
                    metadata={
                        "title": title,
                        "meeting_type": meeting_type,
                        "start_time": datetime.combine(
                            meeting_date, meeting_time
                        ).isoformat(),
                        "end_time": (
                            datetime.combine(meeting_date, meeting_time)
                            + timedelta(minutes=duration)
                        ).isoformat(),
                        "duration_minutes": duration,
                        "agenda": agenda,
                        "description": description,
                        "participants": [
                            name.strip()
                            for name in participants_input.split(",")
                            if name.strip()
                        ],
                    },
                )

                if result.get("success"):
                    st.success("Meeting processed successfully!")

                    # Show meeting summary
                    with st.expander("Meeting Summary", expanded=True):
                        st.markdown(result.get("summary", "No summary available."))

                    # Show action items
                    if result.get("action_items"):
                        with st.expander("Action Items", expanded=True):
                            for item in result.get("action_items", []):
                                st.markdown(
                                    f"- **{item.get('description')}** - *Assigned to: {item.get('assigned_to', 'Unassigned')}*"
                                )

                    # Option to view full meeting
                    if st.button("View Full Meeting Details"):
                        st.session_state.selected_meeting_id = result.get("meeting_id")
                        st.session_state.current_page = "Meeting History"
                        st.rerun()
                else:
                    st.error(
                        f"Failed to process meeting: {result.get('message', 'Unknown error')}"
                    )


def render_text_input(user: Dict[str, Any], user_teams: List[Dict[str, Any]]):
    """Render the text input section."""
    st.header("Enter Meeting Transcript")
    st.markdown("Paste your meeting transcript directly into the text area below.")

    with st.form("transcript_input_form"):
        # Transcript input
        transcript = st.text_area("Meeting Transcript", height=300)

        # Basic meeting information
        title = st.text_input("Meeting Title", value="Team Meeting")

        col1, col2 = st.columns(2)
        with col1:
            meeting_date = st.date_input("Meeting Date", value=datetime.now())
        with col2:
            meeting_time = st.time_input("Meeting Time", value=datetime.now().time())

        col1, col2 = st.columns(2)
        with col1:
            duration = st.number_input(
                "Duration (minutes)", min_value=1, value=30, step=5
            )
        with col2:
            meeting_type = st.selectbox(
                "Meeting Type", options=[t.value for t in MeetingType]
            )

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

        # Submit button
        submit_button = st.form_submit_button("Process Transcript")

        if submit_button:
            if not transcript.strip():
                st.error("Please enter a transcript.")
                return

            if not team_id:
                st.error("Please select a team.")
                return

            # Process the transcript
            with st.spinner("Processing transcript..."):
                result = process_transcript(
                    transcript=transcript,
                    user_id=user.get("id"),
                    team_id=team_id,
                    metadata={
                        "title": title,
                        "meeting_type": meeting_type,
                        "start_time": datetime.combine(
                            meeting_date, meeting_time
                        ).isoformat(),
                        "end_time": (
                            datetime.combine(meeting_date, meeting_time)
                            + timedelta(minutes=duration)
                        ).isoformat(),
                        "duration_minutes": duration,
                        "agenda": agenda,
                        "participants": [
                            name.strip()
                            for name in participants_input.split(",")
                            if name.strip()
                        ],
                    },
                )

                if result.get("success"):
                    st.success("Meeting processed successfully!")

                    # Show meeting summary
                    with st.expander("Meeting Summary", expanded=True):
                        st.markdown(result.get("summary", "No summary available."))

                    # Show action items
                    if result.get("action_items"):
                        with st.expander("Action Items", expanded=True):
                            for item in result.get("action_items", []):
                                st.markdown(
                                    f"- **{item.get('description')}** - *Assigned to: {item.get('assigned_to', 'Unassigned')}*"
                                )

                    # Option to view full meeting
                    if st.button("View Full Meeting Details"):
                        st.session_state.selected_meeting_id = result.get("meeting_id")
                        st.session_state.current_page = "Meeting History"
                        st.rerun()
                else:
                    st.error(
                        f"Failed to process meeting: {result.get('message', 'Unknown error')}"
                    )


def process_uploaded_file(
    uploaded_file: BinaryIO, user_id: int, team_id: int, metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """Process an uploaded meeting file."""
    try:
        # Create temp file
        with tempfile.NamedTemporaryFile(
            delete=False, suffix="." + uploaded_file.name.split(".")[-1]
        ) as tmp_file:
            # Write uploaded file to temp file
            tmp_file.write(uploaded_file.getvalue())
            temp_path = tmp_file.name

        # Process based on file type
        file_ext = uploaded_file.name.split(".")[-1].lower()

        if is_audio_file(uploaded_file.name) or is_video_file(uploaded_file.name):
            # For audio/video, we need to transcribe first
            transcription_agent = agent_manager.get_agent("transcription_agent")
            if not transcription_agent:
                return {
                    "success": False,
                    "message": "Transcription agent not available",
                }

            # Run the async operation in a blocking way since Streamlit doesn't support async
            transcript_result = asyncio.run(
                transcription_agent.transcribe_file(
                    file_path=temp_path, language=metadata.get("language", "en")
                )
            )

            if not transcript_result.success:
                os.unlink(temp_path)
                return {
                    "success": False,
                    "message": f"Transcription failed: {transcript_result.message}",
                }

            transcript = transcript_result.data.get("transcript", "")

            # Process the transcript
            result = process_transcript(
                transcript, user_id, team_id, metadata, temp_path, file_ext
            )
            os.unlink(temp_path)
            return result

        elif is_text_file(uploaded_file.name):
            # For text files, read the content directly
            with open(temp_path, "r") as f:
                transcript = f.read()

            # Process the transcript
            result = process_transcript(
                transcript, user_id, team_id, metadata, temp_path, file_ext
            )
            os.unlink(temp_path)
            return result

        else:
            os.unlink(temp_path)
            return {"success": False, "message": f"Unsupported file type: {file_ext}"}

    except Exception as e:
        logger.error(f"Error processing file: {e}")
        return {"success": False, "message": f"Error processing file: {str(e)}"}


def process_transcript(
    transcript: str,
    user_id: int,
    team_id: int,
    metadata: Dict[str, Any],
    file_path: str = None,
    file_type: str = None,
) -> Dict[str, Any]:
    """Process a meeting transcript."""
    try:
        # Use summarization agent
        summarization_agent = agent_manager.get_agent("summarization_agent")
        if not summarization_agent:
            return {"success": False, "message": "Summarization agent not available"}

        # Generate summary
        summary_result = asyncio.run(
            summarization_agent.summarize_meeting(
                transcript=transcript, meeting_metadata=metadata
            )
        )

        if not summary_result.success:
            return {
                "success": False,
                "message": f"Summary generation failed: {summary_result.message}",
            }

        summary = summary_result.data.get("summary", "")

        # Use action extraction agent
        action_agent = agent_manager.get_agent("action_extraction_agent")
        if not action_agent:
            return {
                "success": False,
                "message": "Action extraction agent not available",
            }

        # Extract action items
        action_result = asyncio.run(
            action_agent.extract_action_items(
                transcript=transcript, participants=metadata.get("participants", [])
            )
        )

        action_items = []
        if action_result.success:
            action_items = action_result.data.get("action_items", [])

        # Save meeting in database
        from core.database.repositories.meeting_repository import MeetingRepository

        meeting_repo = MeetingRepository()

        meeting = meeting_repo.create_meeting(
            user_id=user_id,
            team_id=team_id,
            metadata=metadata,
            transcript=transcript,
            summary=summary,
            file_path=file_path,
            file_type=file_type,
        )

        if not meeting:
            return {"success": False, "message": "Failed to save meeting to database"}

        # Save action items
        # (This would be expanded to use ActionItemRepository)

        return {
            "success": True,
            "message": "Meeting processed successfully",
            "meeting_id": meeting.id,
            "summary": summary,
            "action_items": action_items,
        }

    except Exception as e:
        logger.error(f"Error processing transcript: {e}")
        return {"success": False, "message": f"Error processing transcript: {str(e)}"}
