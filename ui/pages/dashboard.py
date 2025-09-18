"""
Dashboard page for the AI Meeting Minutes Tracker.
Shows overview of meetings, recent activity, and analytics.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, List

from ui.utils.session_manager import SessionManager
from ui.components.metrics import render_metrics_cards
from core.models.meeting import MeetingStatus, MeetingType
from core.models.action_item import ActionItemStatus
from core.database.repositories.meeting_repository import MeetingRepository
from services.meeting_service import get_meeting_service

# Initialize services
logger = logging.getLogger(__name__)
session_manager = SessionManager()
meeting_service = get_meeting_service()
meeting_repo = MeetingRepository()


def render_page():
    """Render the dashboard page."""
    st.title("Dashboard")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams
    user_teams = session_manager.get_user_teams()
    team_ids = [team.get("id") for team in user_teams]

    # Add greeting with user name and current time
    current_hour = datetime.now().hour
    greeting = (
        "Good morning"
        if 5 <= current_hour < 12
        else "Good afternoon" if 12 <= current_hour < 18 else "Good evening"
    )
    st.markdown(f"### {greeting}, {user.get('full_name', 'User')}!")

    # Show last login info
    last_login = user.get("last_login")
    if last_login:
        st.markdown(f"*Last login: {last_login}*")

    st.markdown("---")

    # Render metrics cards
    meeting_stats = meeting_repo.get_meeting_stats(team_ids)
    render_metrics_summary(meeting_stats)

    # Create layout
    col1, col2 = st.columns([2, 1])

    with col1:
        render_recent_meetings(user["id"], team_ids)

    with col2:
        render_upcoming_tasks(user["id"])
        render_meeting_trends(team_ids)


def render_metrics_summary(meeting_stats: Dict[str, Any]):
    """Render summary metrics cards."""

    # Calculate completion rate for action items (if we have data)
    completion_rate = 0
    if meeting_stats.get("total_action_items", 0) > 0:
        completed = meeting_stats.get("completed_actions", 0)
        total = meeting_stats.get("total_action_items", 0)
        completion_rate = int((completed / total) * 100) if total > 0 else 0

    # Prepare metrics data
    metrics = [
        {
            "title": "Total Meetings",
            "value": meeting_stats.get("total_meetings", 0),
            "delta": meeting_stats.get("new_meetings_this_month", 3),
            "delta_description": "this month",
        },
        {
            "title": "Action Items",
            "value": meeting_stats.get("total_action_items", 0),
            "delta": meeting_stats.get("action_items_change", -2),
            "delta_description": "vs. last month",
        },
        {
            "title": "Completion Rate",
            "value": f"{completion_rate}%",
            "delta": meeting_stats.get("completion_rate_change", 5),
            "delta_description": "vs. last month",
        },
        {
            "title": "Avg. Meeting Duration",
            "value": f"{meeting_stats.get('avg_duration', 0)} min",
            "delta": meeting_stats.get("duration_change", -5),
            "delta_description": "vs. last month",
        },
    ]

    render_metrics_cards(metrics)


def render_recent_meetings(user_id: int, team_ids: List[int]):
    """Render recent meetings section."""
    st.subheader("Recent Meetings")

    # Get recent meetings
    recent_meetings = meeting_service.get_recent_meetings(user_id, team_ids, limit=5)

    if not recent_meetings:
        st.info("No recent meetings found.")
        return

    # Display meetings in cards
    for meeting in recent_meetings:
        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.markdown(f"#### {meeting.get('title', 'Untitled Meeting')}")
                st.markdown(f"*{meeting.get('description', 'No description')}*")

            with col2:
                start_time = meeting.get("start_time", "")
                if start_time:
                    st.markdown(f"**Date:** {start_time[:10]}")

                st.markdown(f"**Duration:** {meeting.get('duration_minutes', 0)} min")

            with col3:
                status = meeting.get("status", "completed")
                status_color = {
                    "scheduled": "blue",
                    "in_progress": "orange",
                    "completed": "green",
                    "cancelled": "red",
                    "draft": "gray",
                }.get(status, "gray")

                st.markdown(
                    f"<span style='color:{status_color};font-weight:bold;'>{status.upper()}</span>",
                    unsafe_allow_html=True,
                )

                if st.button("View", key=f"view_{meeting.get('id')}"):
                    st.session_state.selected_meeting_id = meeting.get("id")
                    st.session_state.current_page = "Meeting History"
                    st.rerun()

            st.markdown("---")

    if len(recent_meetings) >= 5:
        if st.button("View All Meetings"):
            st.session_state.current_page = "Meeting History"
            st.rerun()


def render_upcoming_tasks(user_id: int):
    """Render upcoming tasks section."""
    st.subheader("Upcoming Tasks")

    # Here you would get actual tasks from your database
    # For now, using placeholder data
    upcoming_tasks = [
        {
            "id": 1,
            "description": "Review meeting minutes",
            "deadline": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            "priority": "high",
        },
        {
            "id": 2,
            "description": "Prepare presentation for next meeting",
            "deadline": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"),
            "priority": "medium",
        },
        {
            "id": 3,
            "description": "Follow up with team members",
            "deadline": (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d"),
            "priority": "low",
        },
    ]

    if not upcoming_tasks:
        st.info("No upcoming tasks found.")
        return

    # Display tasks
    for task in upcoming_tasks:
        with st.container():
            st.markdown(
                f"<div class='action-item-card {task['priority']}-priority'>"
                f"<strong>{task['description']}</strong><br>"
                f"Due: {task['deadline']}"
                f"</div>",
                unsafe_allow_html=True,
            )

    if st.button("View All Tasks"):
        st.session_state.current_page = "Action Items"
        st.rerun()


def render_meeting_trends(team_ids: List[int]):
    """Render meeting trends and statistics."""
    st.subheader("Meeting Trends")

    # Generate sample data - would be replaced with actual data from your repository
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    meeting_counts = [5, 7, 4, 8, 10, 6]

    # Create DataFrame
    df = pd.DataFrame({"Month": months, "Meetings": meeting_counts})

    # Create plotly figure
    fig = px.line(
        df,
        x="Month",
        y="Meetings",
        markers=True,
        title="Meeting Frequency",
        template="plotly_white",
    )

    fig.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=40, b=10),
    )

    st.plotly_chart(fig, use_container_width=True)

    # Show meeting types distribution
    st.subheader("Meeting Types")

    # Sample meeting type data
    meeting_types = {
        "Regular": 12,
        "Review": 8,
        "Planning": 5,
        "One-on-One": 6,
        "Client": 3,
    }

    # Create pie chart for meeting types
    fig = go.Figure(
        data=[
            go.Pie(
                labels=list(meeting_types.keys()),
                values=list(meeting_types.values()),
                hole=0.3,
                marker_colors=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"],
            )
        ]
    )

    fig.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=10, b=10),
    )

    st.plotly_chart(fig, use_container_width=True)

    # Add action item progress chart
    st.subheader("Action Item Status")

    # Sample action item data
    my_actions = 15
    team_actions = 28
    completed = 20

    # Create bar chart for action items
    action_data = pd.DataFrame(
        {
            "Category": ["My Actions", "Team Actions", "Completed"],
            "Count": [my_actions, team_actions, completed],
        }
    )

    fig = px.bar(
        action_data,
        x="Category",
        y="Count",
        color="Category",
        title="Action Item Overview",
        color_discrete_map={
            "My Actions": "#1f77b4",
            "Team Actions": "#ff7f0e",
            "Completed": "#2ca02c",
        },
        labels={"Count": "Number of Items"},
        text_auto=True,
    )

    fig.update_layout(height=250, margin=dict(l=10, r=10, t=40, b=10), showlegend=False)

    st.plotly_chart(fig, use_container_width=True)

    # Show action items table
    st.subheader("My Action Items")

    # Sample action items - replace with real data
    my_action_items = [
        {
            "title": "Prepare slides for presentation",
            "status": "in_progress",
            "due_date": datetime.now() + timedelta(days=2),
            "priority": "high",
        },
        {
            "title": "Review budget proposal",
            "status": "not_started",
            "due_date": datetime.now() + timedelta(days=5),
            "priority": "medium",
        },
        {
            "title": "Team lunch reservation",
            "status": "completed",
            "due_date": datetime.now() - timedelta(days=1),
            "priority": "low",
        },
    ]

    if my_action_items:
        for action in my_action_items:
            with st.container():
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"**{action['title']}**")
                    st.markdown(f"Status: {action['status'].title()}")

                with col2:
                    # Due date badge
                    if action["due_date"]:
                        due_date = action["due_date"]
                        days_until = (due_date - datetime.now()).days

                        if days_until < 0:
                            st.markdown(f"🚨 **Overdue by {abs(days_until)} days**")
                        elif days_until == 0:
                            st.markdown("🔥 **Due today**")
                        elif days_until <= 3:
                            st.markdown(f"⏰ Due in {days_until} days")
                        else:
                            st.markdown(f"📅 Due {due_date.strftime('%m/%d/%Y')}")

                # Priority indicator
                priority_colors = {"high": "🔴", "medium": "🟡", "low": "🟢"}
                priority_icon = priority_colors.get(action["priority"], "⚫")

                st.markdown(f"Priority: {priority_icon} {action['priority'].title()}")

                st.markdown("---")
    else:
        st.info("No action items found.")


def render_team_activity(team_ids: List[int]):
    """Render team activity section."""
    st.subheader("Team Activity")

    # Sample team activity data - replace with real data
    team_activity = [
        {
            "team": "Marketing",
            "recent_meeting": "Marketing Strategy Update",
            "next_meeting": "Campaign Planning Session",
            "action_items": 5,
        },
        {
            "team": "Sales",
            "recent_meeting": "Quarterly Sales Review",
            "next_meeting": "Sales Training Workshop",
            "action_items": 8,
        },
        {
            "team": "Development",
            "recent_meeting": "Sprint Retrospective",
            "next_meeting": "Sprint Planning",
            "action_items": 3,
        },
    ]

    for activity in team_activity:
        with st.container():
            st.markdown(f"### {activity['team']}")

            # Recent meeting
            st.markdown(f"**Recent Meeting:** {activity['recent_meeting']}")

            # Next meeting
            st.markdown(f"**Next Meeting:** {activity['next_meeting']}")

            # Action items
            st.markdown(f"**Action Items:** {activity['action_items']}")

            st.markdown("---")


def render_meeting_notes(meeting_id: int):
    """Render meeting notes section."""
    st.subheader("Meeting Notes")

    # Here you would fetch the actual meeting notes from your database
    # For now, using placeholder text
    st.markdown("**Meeting Title:** Project Kickoff")
    st.markdown("**Date:** 2023-10-01")
    st.markdown("**Attendees:** John, Jane, Doe")

    st.markdown("---")

    st.markdown("**Notes:**")
    st.markdown("- Discussed project goals and objectives.")
    st.markdown("- Assigned initial tasks to team members.")
    st.markdown("- Set next meeting date: 2023-10-08")

    st.markdown("---")

    st.markdown("**Action Items:**")
    st.markdown("- [ ] Prepare project charter (Assigned to: John)")
    st.markdown("- [ ] Design wireframes (Assigned to: Jane)")
    st.markdown("- [ ] Set up project repository (Assigned to: Doe)")

    if st.button("Edit Notes"):
        st.session_state.current_page = "Edit Meeting Notes"
        st.session_state.selected_meeting_id = meeting_id
        st.rerun()


def render_meeting_details(meeting_id: int):
    """Render detailed view of a meeting."""
    st.subheader("Meeting Details")

    # Here you would fetch the actual meeting details from your database
    # For now, using placeholder data
    meeting = {
        "title": "Project Kickoff",
        "description": "Initial meeting to discuss project goals and setup.",
        "scheduled_start": datetime(2023, 10, 1, 10, 0),
        "scheduled_end": datetime(2023, 10, 1, 11, 0),
        "actual_start": datetime(2023, 10, 1, 10, 5),
        "actual_end": datetime(2023, 10, 1, 10, 55),
        "status": MeetingStatus.COMPLETED.value,
        "meeting_type": MeetingType.REGULAR.value,
        "participants": [
            {"full_name": "John Doe", "email": "john.doe@example.com"},
            {"full_name": "Jane Smith", "email": "jane.smith@example.com"},
        ],
        "agenda": "Discuss project kickoff tasks and timelines.",
        "notes": "Kickoff meeting was successful. Team is aligned on project goals.",
        "action_items": [
            {
                "title": "Prepare project charter",
                "status": ActionItemStatus.NOT_STARTED.value,
            },
            {
                "title": "Design wireframes",
                "status": ActionItemStatus.IN_PROGRESS.value,
            },
            {
                "title": "Set up project repository",
                "status": ActionItemStatus.COMPLETED.value,
            },
        ],
    }

    # Display meeting title and status
    st.markdown(f"### {meeting['title']}")
    st.markdown(f"Status: **{meeting['status'].title()}**")

    # Meeting details
    st.markdown("#### Details")
    st.markdown(f"**Type:** {meeting['meeting_type'].title()}")
    st.markdown(
        f"**Scheduled:** {meeting['scheduled_start']} - {meeting['scheduled_end']}"
    )
    st.markdown(f"**Actual:** {meeting['actual_start']} - {meeting['actual_end']}")

    # Participants
    st.markdown("#### Participants")
    for participant in meeting["participants"]:
        st.markdown(f"- {participant['full_name']} ({participant['email']})")

    # Agenda and notes
    st.markdown("#### Agenda")
    st.markdown(meeting["agenda"])

    st.markdown("#### Notes")
    st.markdown(meeting["notes"])

    # Action items
    st.markdown("#### Action Items")
    for action in meeting["action_items"]:
        st.markdown(
            f"- [ ] {action['title']} (Status: {action['status'].replace('_', ' ').title()})"
        )

    if st.button("Edit Meeting"):
        st.session_state.current_page = "Edit Meeting"
        st.session_state.selected_meeting_id = meeting_id
        st.rerun()

    if st.button("Delete Meeting"):
        # Here you would add the logic to delete the meeting
        st.success("Meeting deleted successfully.")
        st.session_state.current_page = "Dashboard"
        st.rerun()


def render_page():
    """Render the dashboard page."""
    st.title("Dashboard")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams
    user_teams = session_manager.get_user_teams()
    team_ids = [team.get("id") for team in user_teams]

    # Add greeting with user name and current time
    current_hour = datetime.now().hour
    greeting = (
        "Good morning"
        if 5 <= current_hour < 12
        else "Good afternoon" if 12 <= current_hour < 18 else "Good evening"
    )
    st.markdown(f"### {greeting}, {user.get('full_name', 'User')}!")

    # Show last login info
    last_login = user.get("last_login")
    if last_login:
        st.markdown(f"*Last login: {last_login}*")

    st.markdown("---")

    # Render metrics cards
    meeting_stats = meeting_repo.get_meeting_stats(team_ids)
    render_metrics_summary(meeting_stats)

    # Create layout
    col1, col2 = st.columns([2, 1])

    with col1:
        render_recent_meetings(user["id"], team_ids)

    with col2:
        render_upcoming_tasks(user["id"])
        render_meeting_trends(team_ids)


def render_metrics_summary(meeting_stats: Dict[str, Any]):
    """Render summary metrics cards."""

    # Calculate completion rate for action items (if we have data)
    completion_rate = 0
    if meeting_stats.get("total_action_items", 0) > 0:
        completed = meeting_stats.get("completed_actions", 0)
        total = meeting_stats.get("total_action_items", 0)
        completion_rate = int((completed / total) * 100) if total > 0 else 0

    # Prepare metrics data
    metrics = [
        {
            "title": "Total Meetings",
            "value": meeting_stats.get("total_meetings", 0),
            "delta": meeting_stats.get("new_meetings_this_month", 3),
            "delta_description": "this month",
        },
        {
            "title": "Action Items",
            "value": meeting_stats.get("total_action_items", 0),
            "delta": meeting_stats.get("action_items_change", -2),
            "delta_description": "vs. last month",
        },
        {
            "title": "Completion Rate",
            "value": f"{completion_rate}%",
            "delta": meeting_stats.get("completion_rate_change", 5),
            "delta_description": "vs. last month",
        },
        {
            "title": "Avg. Meeting Duration",
            "value": f"{meeting_stats.get('avg_duration', 0)} min",
            "delta": meeting_stats.get("duration_change", -5),
            "delta_description": "vs. last month",
        },
    ]

    render_metrics_cards(metrics)


def render_recent_meetings(user_id: int, team_ids: List[int]):
    """Render recent meetings section."""
    st.subheader("Recent Meetings")

    # Get recent meetings
    recent_meetings = meeting_service.get_recent_meetings(user_id, team_ids, limit=5)

    if not recent_meetings:
        st.info("No recent meetings found.")
        return

    # Display meetings in cards
    for meeting in recent_meetings:
        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.markdown(f"#### {meeting.get('title', 'Untitled Meeting')}")
                st.markdown(f"*{meeting.get('description', 'No description')}*")

            with col2:
                start_time = meeting.get("start_time", "")
                if start_time:
                    st.markdown(f"**Date:** {start_time[:10]}")

                st.markdown(f"**Duration:** {meeting.get('duration_minutes', 0)} min")

            with col3:
                status = meeting.get("status", "completed")
                status_color = {
                    "scheduled": "blue",
                    "in_progress": "orange",
                    "completed": "green",
                    "cancelled": "red",
                    "draft": "gray",
                }.get(status, "gray")

                st.markdown(
                    f"<span style='color:{status_color};font-weight:bold;'>{status.upper()}</span>",
                    unsafe_allow_html=True,
                )

                if st.button("View", key=f"view_{meeting.get('id')}"):
                    st.session_state.selected_meeting_id = meeting.get("id")
                    st.session_state.current_page = "Meeting History"
                    st.rerun()

            st.markdown("---")

    if len(recent_meetings) >= 5:
        if st.button("View All Meetings"):
            st.session_state.current_page = "Meeting History"
            st.rerun()


def render_upcoming_tasks(user_id: int):
    """Render upcoming tasks section."""
    st.subheader("Upcoming Tasks")

    # Here you would get actual tasks from your database
    # For now, using placeholder data
    upcoming_tasks = [
        {
            "id": 1,
            "description": "Review meeting minutes",
            "deadline": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            "priority": "high",
        },
        {
            "id": 2,
            "description": "Prepare presentation for next meeting",
            "deadline": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"),
            "priority": "medium",
        },
        {
            "id": 3,
            "description": "Follow up with team members",
            "deadline": (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d"),
            "priority": "low",
        },
    ]

    if not upcoming_tasks:
        st.info("No upcoming tasks found.")
        return

    # Display tasks
    for task in upcoming_tasks:
        with st.container():
            st.markdown(
                f"<div class='action-item-card {task['priority']}-priority'>"
                f"<strong>{task['description']}</strong><br>"
                f"Due: {task['deadline']}"
                f"</div>",
                unsafe_allow_html=True,
            )

    if st.button("View All Tasks"):
        st.session_state.current_page = "Action Items"
        st.rerun()


def render_meeting_trends(team_ids: List[int]):
    """Render meeting trends and statistics."""
    st.subheader("Meeting Trends")

    # Generate sample data - would be replaced with actual data from your repository
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    meeting_counts = [5, 7, 4, 8, 10, 6]

    # Create DataFrame
    df = pd.DataFrame({"Month": months, "Meetings": meeting_counts})

    # Create plotly figure
    fig = px.line(
        df,
        x="Month",
        y="Meetings",
        markers=True,
        title="Meeting Frequency",
        template="plotly_white",
    )

    fig.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=40, b=10),
    )

    st.plotly_chart(fig, use_container_width=True)

    # Show meeting types distribution
    st.subheader("Meeting Types")

    # Sample meeting type data
    meeting_types = {
        "Regular": 12,
        "Review": 8,
        "Planning": 5,
        "One-on-One": 6,
        "Client": 3,
    }

    # Create pie chart for meeting types
    fig = go.Figure(
        data=[
            go.Pie(
                labels=list(meeting_types.keys()),
                values=list(meeting_types.values()),
                hole=0.3,
                marker_colors=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"],
            )
        ]
    )

    fig.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=10, b=10),
    )

    st.plotly_chart(fig, use_container_width=True)

    # Add action item progress chart
    st.subheader("Action Item Status")

    # Sample action item data
    my_actions = 15
    team_actions = 28
    completed = 20

    # Create bar chart for action items
    action_data = pd.DataFrame(
        {
            "Category": ["My Actions", "Team Actions", "Completed"],
            "Count": [my_actions, team_actions, completed],
        }
    )

    fig = px.bar(
        action_data,
        x="Category",
        y="Count",
        color="Category",
        title="Action Item Overview",
        color_discrete_map={
            "My Actions": "#1f77b4",
            "Team Actions": "#ff7f0e",
            "Completed": "#2ca02c",
        },
        labels={"Count": "Number of Items"},
        text_auto=True,
    )

    fig.update_layout(height=250, margin=dict(l=10, r=10, t=40, b=10), showlegend=False)

    st.plotly_chart(fig, use_container_width=True)

    # Show action items table
    st.subheader("My Action Items")

    # Sample action items - replace with real data
    my_action_items = [
        {
            "title": "Prepare slides for presentation",
            "status": "in_progress",
            "due_date": datetime.now() + timedelta(days=2),
            "priority": "high",
        },
        {
            "title": "Review budget proposal",
            "status": "not_started",
            "due_date": datetime.now() + timedelta(days=5),
            "priority": "medium",
        },
        {
            "title": "Team lunch reservation",
            "status": "completed",
            "due_date": datetime.now() - timedelta(days=1),
            "priority": "low",
        },
    ]

    if my_action_items:
        for action in my_action_items:
            with st.container():
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"**{action['title']}**")
                    st.markdown(f"Status: {action['status'].title()}")

                with col2:
                    # Due date badge
                    if action["due_date"]:
                        due_date = action["due_date"]
                        days_until = (due_date - datetime.now()).days

                        if days_until < 0:
                            st.markdown(f"🚨 **Overdue by {abs(days_until)} days**")
                        elif days_until == 0:
                            st.markdown("🔥 **Due today**")
                        elif days_until <= 3:
                            st.markdown(f"⏰ Due in {days_until} days")
                        else:
                            st.markdown(f"📅 Due {due_date.strftime('%m/%d/%Y')}")

                # Priority indicator
                priority_colors = {"high": "🔴", "medium": "🟡", "low": "🟢"}
                priority_icon = priority_colors.get(action["priority"], "⚫")

                st.markdown(f"Priority: {priority_icon} {action['priority'].title()}")

                st.markdown("---")
    else:
        st.info("No action items found.")


def render_team_activity(team_ids: List[int]):
    """Render team activity section."""
    st.subheader("Team Activity")

    # Sample team activity data - replace with real data
    team_activity = [
        {
            "team": "Marketing",
            "recent_meeting": "Marketing Strategy Update",
            "next_meeting": "Campaign Planning Session",
            "action_items": 5,
        },
        {
            "team": "Sales",
            "recent_meeting": "Quarterly Sales Review",
            "next_meeting": "Sales Training Workshop",
            "action_items": 8,
        },
        {
            "team": "Development",
            "recent_meeting": "Sprint Retrospective",
            "next_meeting": "Sprint Planning",
            "action_items": 3,
        },
    ]

    for activity in team_activity:
        with st.container():
            st.markdown(f"### {activity['team']}")

            # Recent meeting
            st.markdown(f"**Recent Meeting:** {activity['recent_meeting']}")

            # Next meeting
            st.markdown(f"**Next Meeting:** {activity['next_meeting']}")

            # Action items
            st.markdown(f"**Action Items:** {activity['action_items']}")

            st.markdown("---")


def render_meeting_notes(meeting_id: int):
    """Render meeting notes section."""
    st.subheader("Meeting Notes")

    # Here you would fetch the actual meeting notes from your database
    # For now, using placeholder text
    st.markdown("**Meeting Title:** Project Kickoff")
    st.markdown("**Date:** 2023-10-01")
    st.markdown("**Attendees:** John, Jane, Doe")

    st.markdown("---")

    st.markdown("**Notes:**")
    st.markdown("- Discussed project goals and objectives.")
    st.markdown("- Assigned initial tasks to team members.")
    st.markdown("- Set next meeting date: 2023-10-08")

    st.markdown("---")

    st.markdown("**Action Items:**")
    st.markdown("- [ ] Prepare project charter (Assigned to: John)")
    st.markdown("- [ ] Design wireframes (Assigned to: Jane)")
    st.markdown("- [ ] Set up project repository (Assigned to: Doe)")

    if st.button("Edit Notes"):
        st.session_state.current_page = "Edit Meeting Notes"
        st.session_state.selected_meeting_id = meeting_id
        st.rerun()


def render_meeting_details(meeting_id: int):
    """Render detailed view of a meeting."""
    st.subheader("Meeting Details")

    # Here you would fetch the actual meeting details from your database
    # For now, using placeholder data
    meeting = {
        "title": "Project Kickoff",
        "description": "Initial meeting to discuss project goals and setup.",
        "scheduled_start": datetime(2023, 10, 1, 10, 0),
        "scheduled_end": datetime(2023, 10, 1, 11, 0),
        "actual_start": datetime(2023, 10, 1, 10, 5),
        "actual_end": datetime(2023, 10, 1, 10, 55),
        "status": MeetingStatus.COMPLETED.value,
        "meeting_type": MeetingType.REGULAR.value,
        "participants": [
            {"full_name": "John Doe", "email": "john.doe@example.com"},
            {"full_name": "Jane Smith", "email": "jane.smith@example.com"},
        ],
        "agenda": "Discuss project kickoff tasks and timelines.",
        "notes": "Kickoff meeting was successful. Team is aligned on project goals.",
        "action_items": [
            {
                "title": "Prepare project charter",
                "status": ActionItemStatus.NOT_STARTED.value,
            },
            {
                "title": "Design wireframes",
                "status": ActionItemStatus.IN_PROGRESS.value,
            },
            {
                "title": "Set up project repository",
                "status": ActionItemStatus.COMPLETED.value,
            },
        ],
    }

    # Display meeting title and status
    st.markdown(f"### {meeting['title']}")
    st.markdown(f"Status: **{meeting['status'].title()}**")

    # Meeting details
    st.markdown("#### Details")
    st.markdown(f"**Type:** {meeting['meeting_type'].title()}")
    st.markdown(
        f"**Scheduled:** {meeting['scheduled_start']} - {meeting['scheduled_end']}"
    )
    st.markdown(f"**Actual:** {meeting['actual_start']} - {meeting['actual_end']}")

    # Participants
    st.markdown("#### Participants")
    for participant in meeting["participants"]:
        st.markdown(f"- {participant['full_name']} ({participant['email']})")

    # Agenda and notes
    st.markdown("#### Agenda")
    st.markdown(meeting["agenda"])

    st.markdown("#### Notes")
    st.markdown(meeting["notes"])

    # Action items
    st.markdown("#### Action Items")
    for action in meeting["action_items"]:
        st.markdown(
            f"- [ ] {action['title']} (Status: {action['status'].replace('_', ' ').title()})"
        )

    if st.button("Edit Meeting"):
        st.session_state.current_page = "Edit Meeting"
        st.session_state.selected_meeting_id = meeting_id
        st.rerun()

    if st.button("Delete Meeting"):
        # Here you would add the logic to delete the meeting
        st.success("Meeting deleted successfully.")
        st.session_state.current_page = "Dashboard"
        st.rerun()
