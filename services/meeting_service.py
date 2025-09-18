"""
Meeting service for the AI Meeting Tracker application.
Handles meeting creation, processing, and retrieval.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple, BinaryIO
import os
import uuid
from datetime import datetime
import tempfile
import asyncio

from config.settings import get_settings, Paths
from core.database.connection import get_session
from core.database.repositories.meeting_repository import MeetingRepository
from services.vector_store import get_vector_store
from services.embedding_service import get_embedding_service
from agents.base_agent import agent_manager
from core.models.meeting import Meeting, MeetingType
from utils.file_utils import is_audio_file, is_video_file, get_file_extension

logger = logging.getLogger(__name__)
settings = get_settings()


class MeetingService:
    """Service for processing and managing meetings."""

    def __init__(self):
        """Initialize the meeting service."""
        self.vector_store = get_vector_store()
        self.embedding_service = get_embedding_service()
        self.meeting_repo = MeetingRepository()

    async def process_file(
        self,
        file: BinaryIO,
        filename: str,
        user_id: int,
        team_id: int,
        metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process an uploaded meeting file.

        Args:
            file: File object
            filename: Name of the file
            user_id: ID of the user uploading the file
            team_id: ID of the team the meeting belongs to
            metadata: Meeting metadata (title, date, etc.)

        Returns:
            Dictionary with processing results
        """
        try:
            # Generate unique filename
            file_ext = get_file_extension(filename)
            unique_id = str(uuid.uuid4())
            new_filename = f"{unique_id}.{file_ext}"
            file_path = os.path.join(Paths.UPLOADS_DIR, new_filename)

            # Save file
            with open(file_path, "wb") as f:
                f.write(file.read())

            # Process file based on type
            if is_audio_file(filename) or is_video_file(filename):
                return await self._process_audio_video(
                    file_path, user_id, team_id, metadata
                )
            else:
                return {
                    "success": False,
                    "message": "Unsupported file format",
                    "file_path": file_path,
                }

        except Exception as e:
            logger.error(f"Error processing meeting file: {e}")
            return {"success": False, "message": f"Error processing file: {str(e)}"}

    async def _process_audio_video(
        self, file_path: str, user_id: int, team_id: int, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process audio or video file.

        Args:
            file_path: Path to the saved file
            user_id: ID of the user
            team_id: ID of the team
            metadata: Meeting metadata

        Returns:
            Dictionary with processing results
        """
        try:
            # Get transcription agent
            transcription_agent = agent_manager.get_agent("transcription_agent")
            if not transcription_agent:
                return {
                    "success": False,
                    "message": "Transcription agent not available",
                }

            # Transcribe the file
            transcription_result = await transcription_agent.transcribe_file(
                file_path=file_path, language=metadata.get("language", "en")
            )

            if not transcription_result.success:
                return {
                    "success": False,
                    "message": f"Transcription failed: {transcription_result.message}",
                }

            transcript = transcription_result.data.get("transcript", "")

            # Get summarization agent
            summarization_agent = agent_manager.get_agent("summarization_agent")
            if not summarization_agent:
                return {
                    "success": False,
                    "message": "Summarization agent not available",
                }

            # Create summary
            summarization_result = await summarization_agent.summarize_meeting(
                transcript=transcript, meeting_metadata=metadata
            )

            if not summarization_result.success:
                return {
                    "success": False,
                    "message": f"Summarization failed: {summarization_result.message}",
                }

            summary = summarization_result.data.get("summary", "")

            # Get action extraction agent
            action_agent = agent_manager.get_agent("action_extraction_agent")
            if not action_agent:
                return {
                    "success": False,
                    "message": "Action extraction agent not available",
                }

            # Extract action items
            action_result = await action_agent.extract_action_items(
                transcript=transcript, participants=metadata.get("participants", [])
            )

            # Save meeting to database
            meeting_type = MeetingType(metadata.get("meeting_type", "regular"))

            session = next(get_session())
            try:
                # Create meeting record
                meeting = self.meeting_repo.create_meeting(
                    user_id=user_id,
                    team_id=team_id,
                    metadata={
                        "title": metadata.get("title", "Untitled Meeting"),
                        "meeting_type": meeting_type.value,
                        "start_time": metadata.get("start_time"),
                        "end_time": metadata.get("end_time"),
                        "duration_minutes": metadata.get("duration_minutes"),
                        "agenda": metadata.get("agenda"),
                    },
                    transcript=transcript,
                    summary=summary,
                    file_path=file_path,
                    file_type=get_file_extension(file_path),
                )

                # Save action items if extracted successfully
                if action_result.success:
                    action_items = action_result.data.get("action_items", [])
                    for item in action_items:
                        # Add action items to database
                        pass  # This would be implemented in ActionItemRepository

                # Store in vector database for semantic search
                self.vector_store.store_meeting(
                    meeting_id=meeting.id,
                    transcript=transcript,
                    summary=summary,
                    metadata={
                        "title": metadata.get("title", "Untitled Meeting"),
                        "meeting_type": meeting_type.value,
                        "team_id": team_id,
                        "creator_id": user_id,
                        "date": metadata.get("start_time", datetime.now().isoformat()),
                    },
                )

                return {
                    "success": True,
                    "message": "Meeting processed successfully",
                    "meeting_id": meeting.id,
                    "transcript": transcript[:500] + "...",  # Preview
                    "summary": summary,
                    "action_items": action_result.data.get("action_items", []),
                }
            finally:
                session.close()

        except Exception as e:
            logger.error(f"Error processing audio/video: {e}")
            return {
                "success": False,
                "message": f"Error processing audio/video: {str(e)}",
            }

    async def search_meetings(
        self, query: str, user_id: int, team_ids: List[int], limit: int = 5
    ) -> Dict[str, Any]:
        """
        Search meetings using semantic search.

        Args:
            query: Search query
            user_id: ID of the user searching
            team_ids: List of team IDs to search in
            limit: Maximum number of results

        Returns:
            Search results
        """
        try:
            # Search in vector database
            search_results = self.vector_store.search(
                query=query, top_k=limit, filter_criteria={"team_id": {"$in": team_ids}}
            )

            # Format results
            formatted_results = []
            for result in search_results:
                meeting_id = result["metadata"].get("meeting_id")
                if meeting_id:
                    # Get meeting details
                    meeting = self.meeting_repo.get_by_id(meeting_id)
                    if meeting:
                        formatted_results.append(
                            {
                                "meeting_id": meeting_id,
                                "title": meeting.title,
                                "date": (
                                    meeting.start_time.isoformat()
                                    if meeting.start_time
                                    else None
                                ),
                                "content_type": result["metadata"].get("content_type"),
                                "relevance_score": result["score"],
                                "snippet": (
                                    result["metadata"].get("chunk_text", "")[:200]
                                    + "..."
                                    if result["metadata"].get("chunk_text")
                                    else ""
                                ),
                            }
                        )

            return {
                "success": True,
                "results": formatted_results,
                "count": len(formatted_results),
                "query": query,
            }
        except Exception as e:
            logger.error(f"Search error: {e}")
            return {
                "success": False,
                "message": f"Search failed: {str(e)}",
                "results": [],
            }

    def get_recent_meetings(
        self, user_id: int, team_ids: List[int], limit: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get recent meetings for a user.

        Args:
            user_id: ID of the user
            team_ids: List of team IDs
            limit: Maximum number of meetings to return

        Returns:
            List of recent meetings
        """
        try:
            meetings = self.meeting_repo.get_recent_meetings(team_ids, limit)
            return [meeting.to_dict() for meeting in meetings]
        except Exception as e:
            logger.error(f"Error fetching recent meetings: {e}")
            return []


# Singleton instance
_meeting_service = None


def get_meeting_service() -> MeetingService:
    """Get the meeting service instance."""
    global _meeting_service
    if _meeting_service is None:
        _meeting_service = MeetingService()
    return _meeting_service
