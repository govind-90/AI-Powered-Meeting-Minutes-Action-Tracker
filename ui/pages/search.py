"""
Search page for the AI Meeting Minutes Tracker.
Handles search functionality across meetings and action items.
"""

import streamlit as st
import time
from datetime import datetime
import logging
from typing import Dict, Any, List, Tuple

from ui.utils.session_manager import SessionManager
from services.vector_store import get_vector_store
from core.database.repositories.meeting_repository import MeetingRepository

# Initialize services
logger = logging.getLogger(__name__)
session_manager = SessionManager()
meeting_repository = MeetingRepository()
vector_store = get_vector_store()


def render_page():
    """Render the search page."""
    st.title("Search")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams for selection
    user_teams = session_manager.get_user_teams()
    team_ids = [team.get("id") for team in user_teams]

    # Search input
    search_query = st.text_input(
        "Search meetings, transcripts, and action items",
        value=st.session_state.get("search_query", ""),
        placeholder="Type keywords or questions...",
        key="search_input",
    )

    # Search options
    col1, col2, col3 = st.columns(3)

    with col1:
        search_type = st.radio(
            "Search Type",
            options=["Semantic", "Keyword"],
            horizontal=True,
            help="Semantic search finds conceptually related content. Keyword search finds exact matches.",
        )

    with col2:
        filter_teams = st.multiselect(
            "Filter by Teams",
            options=team_ids,
            default=team_ids,
            format_func=lambda x: f"Team {x}",
        )

    with col3:
        search_in = st.multiselect(
            "Search In",
            options=["Meetings", "Transcripts", "Summaries", "Action Items"],
            default=["Meetings", "Transcripts", "Summaries"],
        )

    # Execute search
    if search_query:
        st.session_state.search_query = search_query
        with st.spinner("Searching..."):
            # Small delay for better UX
            time.sleep(0.5)

            # Perform search based on selected type
            if search_type == "Semantic":
                search_results = perform_semantic_search(
                    search_query, filter_teams, search_in
                )
            else:
                search_results = perform_keyword_search(
                    search_query, filter_teams, search_in
                )

            # Display results
            render_search_results(search_query, search_results)
    else:
        # Show search tips
        render_search_tips()


def perform_semantic_search(
    query: str, team_ids: List[int], search_in: List[str]
) -> List[Dict[str, Any]]:
    """
    Perform semantic search using vector database.

    Args:
        query: Search query
        team_ids: List of team IDs to search in
        search_in: List of content types to search in

    Returns:
        List of search results
    """
    try:
        # Create metadata filter based on teams and content types
        filter_criteria = {"team_id": {"$in": team_ids}}

        # Add content type filter
        content_types = []
        if "Transcripts" in search_in:
            content_types.append("transcript")
        if "Summaries" in search_in:
            content_types.append("summary")
        if "Action Items" in search_in:
            content_types.append("action_item")
        if "Meetings" in search_in:
            content_types.append("chunk")

        if content_types:
            filter_criteria["content_type"] = {"$in": content_types}

        # Get results from vector store
        vector_results = vector_store.search(
            query=query, top_k=10, filter_criteria=filter_criteria
        )

        # Process and format results
        results = []
        for result in vector_results:
            # Extract metadata
            metadata = result.get("metadata", {})
            meeting_id = metadata.get("meeting_id")

            # Get meeting details if available
            meeting = None
            if meeting_id:
                meeting = meeting_repository.get_by_id(meeting_id)

            results.append(
                {
                    "id": result.get("id", ""),
                    "score": result.get("score", 0),
                    "meeting_id": meeting_id,
                    "meeting_title": meeting.title if meeting else "Unknown Meeting",
                    "meeting_date": meeting.start_time if meeting else None,
                    "content_type": metadata.get("content_type", "unknown"),
                    "content_snippet": (
                        metadata.get("chunk_text", "")[:300]
                        if metadata.get("chunk_text")
                        else ""
                    ),
                    "metadata": metadata,
                }
            )

        return results
    except Exception as e:
        logger.error(f"Error in semantic search: {e}")
        st.error(f"Error performing semantic search: {str(e)}")
        return []


def perform_keyword_search(
    query: str, team_ids: List[int], search_in: List[str]
) -> List[Dict[str, Any]]:
    """
    Perform keyword search using database.

    Args:
        query: Search query
        team_ids: List of team IDs to search in
        search_in: List of content types to search in

    Returns:
        List of search results
    """
    try:
        # Use repository to search meetings
        meetings = meeting_repository.search_meetings(query, team_ids)

        # Process and format results
        results = []
        for meeting in meetings:
            # Create base result
            result = {
                "id": f"meeting-{meeting.id}",
                "score": 1.0,  # No score for keyword search
                "meeting_id": meeting.id,
                "meeting_title": meeting.title,
                "meeting_date": meeting.start_time,
                "content_type": "meeting",
                "content_snippet": (
                    meeting.description[:300] if meeting.description else ""
                ),
                "metadata": {
                    "meeting_id": meeting.id,
                    "team_id": meeting.team_id,
                    "creator_id": meeting.creator_id,
                },
            }
            results.append(result)

            # Add transcript match if applicable and requested
            if (
                "Transcripts" in search_in
                and meeting.transcript
                and query.lower() in meeting.transcript.lower()
            ):
                # Find the context around the match
                context = extract_context(meeting.transcript, query)
                results.append(
                    {
                        "id": f"transcript-{meeting.id}",
                        "score": 0.9,
                        "meeting_id": meeting.id,
                        "meeting_title": meeting.title,
                        "meeting_date": meeting.start_time,
                        "content_type": "transcript",
                        "content_snippet": context,
                        "metadata": {
                            "meeting_id": meeting.id,
                            "team_id": meeting.team_id,
                            "creator_id": meeting.creator_id,
                        },
                    }
                )

            # Add summary match if applicable and requested
            if (
                "Summaries" in search_in
                and meeting.summary
                and query.lower() in meeting.summary.lower()
            ):
                # Find the context around the match
                context = extract_context(meeting.summary, query)
                results.append(
                    {
                        "id": f"summary-{meeting.id}",
                        "score": 0.95,
                        "meeting_id": meeting.id,
                        "meeting_title": meeting.title,
                        "meeting_date": meeting.start_time,
                        "content_type": "summary",
                        "content_snippet": context,
                        "metadata": {
                            "meeting_id": meeting.id,
                            "team_id": meeting.team_id,
                            "creator_id": meeting.creator_id,
                        },
                    }
                )

            # Add action item matches if applicable and requested
            if "Action Items" in search_in and meeting.action_items:
                for action_item in meeting.action_items:
                    if query.lower() in action_item.description.lower():
                        results.append(
                            {
                                "id": f"action-{action_item.id}",
                                "score": 0.85,
                                "meeting_id": meeting.id,
                                "meeting_title": meeting.title,
                                "meeting_date": meeting.start_time,
                                "content_type": "action_item",
                                "content_snippet": action_item.description,
                                "metadata": {
                                    "meeting_id": meeting.id,
                                    "action_item_id": action_item.id,
                                    "status": (
                                        action_item.status.value
                                        if action_item.status
                                        else "unknown"
                                    ),
                                    "assigned_to": (
                                        action_item.assigned_user.full_name
                                        if action_item.assigned_user
                                        else "Unassigned"
                                    ),
                                },
                            }
                        )

        return results
    except Exception as e:
        logger.error(f"Error in keyword search: {e}")
        st.error(f"Error performing keyword search: {str(e)}")
        return []


def extract_context(text: str, query: str, context_length: int = 150) -> str:
    """
    Extract context around a query match in text.

    Args:
        text: Full text to search in
        query: Search query
        context_length: Number of characters of context on each side

    Returns:
        Text snippet with context around match
    """
    if not text or not query:
        return ""

    query_lower = query.lower()
    text_lower = text.lower()

    try:
        # Find position of match
        pos = text_lower.find(query_lower)
        if pos == -1:
            return text[:300] + "..."  # Return beginning if no exact match

        # Calculate context boundaries
        start = max(0, pos - context_length)
        end = min(len(text), pos + len(query) + context_length)

        # Extract context
        context = text[start:end]

        # Add ellipsis if we're not at the beginning/end
        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(text) else ""

        return prefix + context + suffix
    except Exception:
        return text[:300] + "..."  # Fallback


def render_search_results(query: str, results: List[Dict[str, Any]]):
    """
    Render search results.

    Args:
        query: Search query
        results: List of search results
    """
    if not results:
        st.info(
            f"No results found for '{query}'. Try different keywords or search options."
        )
        return

    st.subheader(f"Search Results for '{query}'")
    st.markdown(f"Found {len(results)} results")
    st.markdown("---")

    # Group results by meeting
    meeting_groups = {}
    for result in results:
        meeting_id = result.get("meeting_id")
        if meeting_id not in meeting_groups:
            meeting_groups[meeting_id] = []
        meeting_groups[meeting_id].append(result)

    # Render grouped results
    for meeting_id, group in meeting_groups.items():
        # Sort group by score
        group.sort(key=lambda x: x.get("score", 0), reverse=True)

        # Get meeting info from first result
        first_result = group[0]
        meeting_title = first_result.get("meeting_title", "Unknown Meeting")
        meeting_date = first_result.get("meeting_date")

        # Render meeting header
        with st.container():
            st.markdown(f"### {meeting_title}")
            if meeting_date:
                date_str = (
                    meeting_date.strftime("%B %d, %Y")
                    if hasattr(meeting_date, "strftime")
                    else meeting_date
                )
                st.markdown(f"**Date:** {date_str}")

            # Render individual results
            for i, result in enumerate(group):
                content_type = result.get("content_type", "unknown")
                content_snippet = result.get("content_snippet", "")

                # Style based on content type
                if content_type == "action_item":
                    render_action_item_result(result)
                else:
                    with st.container():
                        st.markdown(
                            f"<div style='padding:10px; background-color:#f8f9fa; border-radius:5px; margin:5px 0;'>"
                            f"<span style='color:#666; font-size:0.8em;'>Found in {content_type}</span><br>"
                            f"{highlight_query(content_snippet, query)}"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

            # Show view button for the meeting
            if st.button("View Full Meeting", key=f"view_{meeting_id}"):
                st.session_state.selected_meeting_id = meeting_id
                st.session_state.current_page = "Meeting History"
                st.rerun()

            st.markdown("---")


def render_action_item_result(result: Dict[str, Any]):
    """
    Render a search result for an action item.

    Args:
        result: Action item search result
    """
    metadata = result.get("metadata", {})
    status = metadata.get("status", "unknown")
    assigned_to = metadata.get("assigned_to", "Unassigned")

    # Determine status color
    status_color = {
        "completed": "green",
        "in_progress": "blue",
        "not_started": "orange",
        "blocked": "red",
        "cancelled": "gray",
        "deferred": "purple",
    }.get(status, "gray")

    # Render action item card
    st.markdown(
        f"<div style='padding:10px; border-left:4px solid {status_color}; margin:5px 0; background-color:#f8f9fa;'>"
        f"<span style='color:#666; font-size:0.8em;'>Action Item</span><br>"
        f"<strong>{result.get('content_snippet', '')}</strong><br>"
        f"<span style='color:{status_color};'>Status: {status}</span> | Assigned to: {assigned_to}"
        f"</div>",
        unsafe_allow_html=True,
    )


def highlight_query(text: str, query: str) -> str:
    """
    Highlight query in text.

    Args:
        text: Text to highlight in
        query: Query to highlight

    Returns:
        HTML with highlighted query
    """
    if not text or not query:
        return text

    try:
        # Case-insensitive replacement
        text_lower = text.lower()
        query_lower = query.lower()

        result = ""
        last_end = 0

        for i in range(len(text_lower)):
            if text_lower[i : i + len(query_lower)] == query_lower:
                # Add text before match
                result += text[last_end:i]
                # Add highlighted match
                result += f"<mark>{text[i:i+len(query_lower)]}</mark>"
                # Update last end position
                last_end = i + len(query_lower)

        # Add remaining text
        result += text[last_end:]

        return result
    except Exception:
        return text


def render_search_tips():
    """Render search tips when no query is entered."""
    st.info("Enter a search query to find information in your meetings")

    with st.expander("Search Tips", expanded=True):
        st.markdown(
            """
        ### Effective Search Strategies
        
        **Semantic Search** works best for:
        - Asking questions about meeting content
        - Finding topics even when exact wording differs
        - Discovering related content across meetings
        
        **Keyword Search** works best for:
        - Finding exact terms or names
        - Looking for specific action items
        - Searching for precise dates or codes
        
        **Recommended Queries:**
        - For action items: "action items for website redesign"
        - For decisions: "budget approval decision"
        - For meeting content: "marketing strategy discussion"
        - For specific people: "[person name] responsibilities"
        """
        )

    # Show recent searches if available
    if "recent_searches" in st.session_state and st.session_state.recent_searches:
        st.subheader("Recent Searches")
        for recent_query in st.session_state.recent_searches:
            col1, col2 = st.columns([5, 1])
            with col1:
                st.markdown(f"• {recent_query}")
            with col2:
                if st.button("Search", key=f"recent_{recent_query}"):
                    st.session_state.search_query = recent_query
                    st.rerun()


# Function to add a search to recent searches
def add_to_recent_searches(query: str, max_recent: int = 5):
    """
    Add a query to recent searches.

    Args:
        query: Search query
        max_recent: Maximum number of recent searches to store
    """
    if not query:
        return

    # Initialize if needed
    if "recent_searches" not in st.session_state:
        st.session_state.recent_searches = []

    # Remove if already exists (to move to top)
    if query in st.session_state.recent_searches:
        st.session_state.recent_searches.remove(query)

    # Add to front
    st.session_state.recent_searches.insert(0, query)

    # Trim list if needed
    st.session_state.recent_searches = st.session_state.recent_searches[:max_recent]
