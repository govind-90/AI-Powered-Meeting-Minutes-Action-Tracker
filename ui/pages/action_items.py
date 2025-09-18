"""
Action Items page for the AI Meeting Minutes Tracker.
Handles task management and tracking.
"""

import streamlit as st
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, List, Optional

from ui.utils.session_manager import SessionManager
from core.models.action_item import ActionItemStatus, ActionItemPriority

# Initialize services
logger = logging.getLogger(__name__)
session_manager = SessionManager()


def render_page():
    """Render the action items page."""
    st.title("Action Items")

    # Get current user
    user = session_manager.get_current_user()
    if not user:
        st.error("User session not found. Please log in again.")
        return

    # Get user teams for selection
    user_teams = session_manager.get_user_teams()
    team_ids = [team.get("id") for team in user_teams]

    # Create tabs for different views
    tab1, tab2, tab3 = st.tabs(["My Tasks", "Team Tasks", "Completed Tasks"])

    with tab1:
        render_my_tasks(user.get("id"))

    with tab2:
        render_team_tasks(team_ids)

    with tab3:
        render_completed_tasks(user.get("id"), team_ids)


def render_my_tasks(user_id: int):
    """Render tasks assigned to the current user."""
    st.header("My Tasks")

    # Get user tasks (mock data for now)
    tasks = get_mock_tasks(user_id, is_completed=False)

    # Add new task button
    if st.button("Add New Task"):
        st.session_state.show_new_task_form = True

    # New task form
    if st.session_state.get("show_new_task_form", False):
        with st.form("new_task_form"):
            st.subheader("New Task")
            description = st.text_input("Task Description")

            col1, col2 = st.columns(2)
            with col1:
                priority = st.selectbox(
                    "Priority", options=[p.value for p in ActionItemPriority]
                )

            with col2:
                deadline = st.date_input(
                    "Deadline", value=datetime.now() + timedelta(days=7)
                )

            # Submit button
            submit_button = st.form_submit_button("Create Task")

            if submit_button:
                if description:
                    # Add task (mock implementation)
                    st.success(f"Task created: {description}")
                    st.session_state.show_new_task_form = False
                    st.rerun()
                else:
                    st.error("Please enter a task description.")

    # Render filter options
    col1, col2 = st.columns(2)

    with col1:
        filter_priority = st.multiselect(
            "Filter by Priority",
            options=[p.value for p in ActionItemPriority],
            default=[ActionItemPriority.HIGH.value, ActionItemPriority.URGENT.value],
        )

    with col2:
        filter_status = st.multiselect(
            "Filter by Status",
            options=[
                s.value
                for s in [
                    ActionItemStatus.NOT_STARTED,
                    ActionItemStatus.IN_PROGRESS,
                    ActionItemStatus.BLOCKED,
                ]
            ],
            default=[
                s.value
                for s in [ActionItemStatus.NOT_STARTED, ActionItemStatus.IN_PROGRESS]
            ],
        )

    # Apply filters
    filtered_tasks = [
        task
        for task in tasks
        if (not filter_priority or task["priority"] in filter_priority)
        and (not filter_status or task["status"] in filter_status)
    ]

    # Sort tasks: first by priority (high to low), then by deadline (sooner to later)
    priority_order = {
        ActionItemPriority.URGENT.value: 0,
        ActionItemPriority.HIGH.value: 1,
        ActionItemPriority.MEDIUM.value: 2,
        ActionItemPriority.LOW.value: 3,
    }

    filtered_tasks.sort(
        key=lambda t: (
            priority_order.get(t["priority"], 999),
            t.get("deadline", "9999-12-31"),
        )
    )

    # Display tasks
    if not filtered_tasks:
        st.info("No tasks found matching your criteria.")
        return

    # Render each task as a card
    for task in filtered_tasks:
        with st.container():
            render_task_card(task)


def render_team_tasks(team_ids: List[int]):
    """Render tasks for the user's teams."""
    st.header("Team Tasks")

    # Team selector
    selected_team = st.selectbox(
        "Select Team",
        options=team_ids,
        format_func=lambda x: f"Team {x}",  # Replace with actual team names
    )

    # Get team tasks (mock data for now)
    tasks = get_mock_team_tasks(selected_team, is_completed=False)

    # Render filter options
    col1, col2, col3 = st.columns(3)

    with col1:
        filter_priority = st.multiselect(
            "Filter by Priority",
            options=[p.value for p in ActionItemPriority],
            default=[],
        )

    with col2:
        filter_status = st.multiselect(
            "Filter by Status",
            options=[
                s.value
                for s in [
                    ActionItemStatus.NOT_STARTED,
                    ActionItemStatus.IN_PROGRESS,
                    ActionItemStatus.BLOCKED,
                ]
            ],
            default=[],
        )

    with col3:
        filter_assignee = st.text_input("Filter by Assignee")

    # Apply filters
    filtered_tasks = [
        task
        for task in tasks
        if (not filter_priority or task["priority"] in filter_priority)
        and (not filter_status or task["status"] in filter_status)
        and (
            not filter_assignee
            or filter_assignee.lower() in task.get("assigned_to", "").lower()
        )
    ]

    # Sort tasks
    filtered_tasks.sort(
        key=lambda t: (t.get("deadline", "9999-12-31"), t.get("priority", ""))
    )

    # Display tasks
    if not filtered_tasks:
        st.info("No team tasks found matching your criteria.")
        return

    # Render each task as a card
    for task in filtered_tasks:
        with st.container():
            render_task_card(task)


def render_completed_tasks(user_id: int, team_ids: List[int]):
    """Render completed tasks."""
    st.header("Completed Tasks")

    # View selector
    view_mode = st.radio(
        "View", options=["My Completed Tasks", "Team Completed Tasks"], horizontal=True
    )

    # Get completed tasks based on view mode
    if view_mode == "My Completed Tasks":
        tasks = get_mock_tasks(user_id, is_completed=True)
    else:
        # Team selector for team view
        selected_team = st.selectbox(
            "Select Team",
            options=team_ids,
            format_func=lambda x: f"Team {x}",  # Replace with actual team names
        )
        tasks = get_mock_team_tasks(selected_team, is_completed=True)

    # Display tasks
    if not tasks:
        st.info("No completed tasks found.")
        return

    # Render each task as a card
    for task in tasks:
        with st.container():
            render_task_card(task)


def render_task_card(task: Dict[str, Any]):
    """Render a single task card."""
    # Determine status color
    status_color = {
        ActionItemStatus.COMPLETED.value: "green",
        ActionItemStatus.IN_PROGRESS.value: "blue",
        ActionItemStatus.NOT_STARTED.value: "orange",
        ActionItemStatus.BLOCKED.value: "red",
        ActionItemStatus.CANCELLED.value: "gray",
        ActionItemStatus.DEFERRED.value: "purple",
    }.get(task.get("status"), "gray")

    # Determine priority indicator
    priority_indicator = {
        ActionItemPriority.URGENT.value: "🔴",
        ActionItemPriority.HIGH.value: "🟠",
        ActionItemPriority.MEDIUM.value: "🟡",
        ActionItemPriority.LOW.value: "🟢",
    }.get(task.get("priority"), "⚪")

    # Calculate days until deadline
    deadline = None
    days_left = ""
    if "deadline" in task and task["deadline"]:
        if isinstance(task["deadline"], str):
            deadline = datetime.fromisoformat(task["deadline"])
        else:
            deadline = task["deadline"]

        days_diff = (deadline - datetime.now()).days

        if days_diff < 0:
            days_left = (
                f"<span style='color:red;'>Overdue by {abs(days_diff)} days</span>"
            )
        elif days_diff == 0:
            days_left = "<span style='color:red;'>Due today</span>"
        elif days_diff == 1:
            days_left = "<span style='color:orange;'>Due tomorrow</span>"
        elif days_diff < 3:
            days_left = f"<span style='color:orange;'>{days_diff} days left</span>"
        else:
            days_left = f"{days_diff} days left"

    with st.container():
        st.markdown(
            f"<div style='padding:15px; border-left:4px solid {status_color}; "
            f"margin:5px 0; background-color:{status_color}10; border-radius:4px;'>"
            f"{priority_indicator} <strong>{task['description']}</strong><br>"
            f"<small>Status: <span style='color:{status_color}'>{task.get('status', 'Unknown')}</span> | "
            f"Assigned to: {task.get('assigned_to', 'Unassigned')} | "
            f"Deadline: {deadline.strftime('%Y-%m-%d') if deadline else 'No deadline'} "
            f"({days_left})</small>"
            f"</div>",
            unsafe_allow_html=True,
        )
