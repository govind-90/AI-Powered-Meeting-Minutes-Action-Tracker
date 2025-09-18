"""
Main Streamlit application for the AI Meeting Tracker.
Entry point for the web interface with authentication and navigation.
"""

import streamlit as st
from datetime import datetime
import asyncio
import logging
import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Configure page
st.set_page_config(
    page_title="AI Meeting Tracker",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",  # Changed to collapsed
)

# Import modules after page config
from config.settings import get_settings
from core.auth.authentication import AuthenticationService
from ui.utils.session_manager import SessionManager
from ui.pages import (
    login,
    dashboard,
    upload,
    live_meeting,
    meeting_history,
    action_items,
    search,
)

# Initialize settings and services
settings = get_settings()
auth_service = AuthenticationService()
session_manager = SessionManager()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Main application function."""
    try:
        session_manager.initialize_session()
        # Hide sidebar completely
        st.markdown(
            """
            <style>
            [data-testid="stSidebar"] {display: none;}
            </style>
        """,
            unsafe_allow_html=True,
        )
        
        if not session_manager.is_authenticated():
            show_landing_page()
        else:
            show_main_application()
    except Exception as e:
        logger.error(f"Application error: {e}")
        st.error(f"An error occurred: {str(e)}")
        st.error("Please refresh the page and try again.")


def show_landing_page():
    """Show the landing page with login or registration only."""
    st.title("Your AI Meeting Minutes and Action Tracker")
    st.markdown("---")
    # Use session state to switch between login and registration
    if "show_register" not in st.session_state:
        st.session_state.show_register = False

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if not st.session_state.show_register:
            st.markdown("### Sign In")
            with st.form("login_form"):
                username = st.text_input("Username", key="login_username")
                password = st.text_input(
                    "Password", type="password", key="login_password"
                )
                submit_button = st.form_submit_button(
                    "Sign In", use_container_width=True
                )
                if submit_button:
                    if username and password:
                        try:
                            user = auth_service.authenticate_user(username, password)
                            if user:
                                session_manager.login_user(user)
                                st.success("Login successful!")
                                # Route to main app after login
                                st.session_state.show_register = False
                                st.rerun()
                            else:
                                st.error("Invalid username or password")
                        except Exception as e:
                            logger.error(f"Login error: {e}")
                            st.error("Login failed. Please try again.")
                    else:
                        st.error("Please enter both username and password")
            st.markdown("---")
            if st.button("Register", use_container_width=True):
                st.session_state.show_register = True
                st.rerun()
        else:
            st.markdown("#### Create New Account")
            with st.form("register_form"):
                reg_username = st.text_input("Username", key="reg_username")
                reg_email = st.text_input("Email", key="reg_email")
                reg_full_name = st.text_input("Full Name", key="reg_full_name")
                reg_password = st.text_input(
                    "Password", type="password", key="reg_password"
                )
                reg_password_confirm = st.text_input(
                    "Confirm Password", type="password", key="reg_password_confirm"
                )
                register_button = st.form_submit_button(
                    "Register", use_container_width=True
                )
                if register_button:
                    if all(
                        [
                            reg_username,
                            reg_email,
                            reg_full_name,
                            reg_password,
                            reg_password_confirm,
                        ]
                    ):
                        if reg_password != reg_password_confirm:
                            st.error("Passwords do not match")
                        elif len(reg_password) < settings.password_min_length:
                            st.error(
                                f"Password must be at least {settings.password_min_length} characters long"
                            )
                        else:
                            try:
                                user = auth_service.create_user(
                                    username=reg_username,
                                    email=reg_email,
                                    password=reg_password,
                                    full_name=reg_full_name,
                                )
                                if user:
                                    st.success(
                                        "Account created successfully! Please sign in."
                                    )
                                    # After registration, go to login page
                                    st.session_state.show_register = False
                                    st.rerun()
                                else:
                                    st.error(
                                        "Failed to create account. Username or email may already exist."
                                    )
                            except Exception as e:
                                logger.error(f"Registration error: {e}")
                                st.error("Registration failed. Please try again.")
                    else:
                        st.error("Please fill in all fields")
            st.markdown("---")
            if st.button("Back to Login", use_container_width=True):
                st.session_state.show_register = False
                st.rerun()


def show_main_application():
    """Show the main application interface with horizontal navigation."""
    # Replace sidebar with horizontal navigation
    st.title("AI Meeting Tracker")
    
    # Create horizontal navigation with tabs
    selected_page = st.tabs([
        "Dashboard", 
        "Upload Meeting", 
        "Live Meeting", 
        "Meeting History", 
        "Action Items", 
        "Search"
    ])
    
    # Add logout button
    col1, col2 = st.columns([10, 1])
    with col2:
        if st.button("Logout"):
            session_manager.logout_user()
            st.rerun()

    # Main content area
    st.markdown('<div class="main-content">', unsafe_allow_html=True)

    # Route to selected tab
    current_tab = st.session_state.get("current_page", "Dashboard")
    if current_tab == "Dashboard":
        dashboard.render_page()
    elif current_tab == "Upload Meeting":
        upload.render_page()
    elif current_tab == "Live Meeting":
        live_meeting.render_page()
    elif current_tab == "Meeting History":
        meeting_history.render_page()
    elif current_tab == "Action Items":
        action_items.render_page()
    elif current_tab == "Search":
        search.render_page()

    st.markdown("</div>", unsafe_allow_html=True)

    # Add custom CSS
    add_custom_css()


def add_custom_css():
    """Add custom CSS styling."""
    st.markdown(
        """
    <style>
    .main-content {
        padding: 1rem;
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
    }
    
    .action-item-card {
        border-left: 4px solid #4CAF50;
        padding: 1rem;
        margin: 0.5rem 0;
        background: #f9f9f9;
        border-radius: 0 0.25rem 0.25rem 0;
    }
    
    .action-item-card.high-priority {
        border-left-color: #f44336;
    }
    
    .action-item-card.medium-priority {
        border-left-color: #ff9800;
    }
    
    .action-item-card.low-priority {
        border-left-color: #4CAF50;
    }
    
    .meeting-card {
        border: 1px solid #ddd;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        background: white;
    }
    
    .meeting-card:hover {
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        transition: box-shadow 0.2s;
    }
    
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.75rem;
        font-weight: bold;
        text-transform: uppercase;
    }
    
    .status-completed {
        background: #d4edda;
        color: #155724;
    }
    
    .status-in-progress {
        background: #fff3cd;
        color: #856404;
    }
    
    .status-not-started {
        background: #f8d7da;
        color: #721c24;
    }
    
    .sidebar-header {
        font-size: 1.2rem;
        font-weight: bold;
        margin-bottom: 1rem;
        color: #333;
    }
    
    .nav-item {
        padding: 0.5rem;
        margin: 0.25rem 0;
        border-radius: 0.25rem;
        cursor: pointer;
        transition: background-color 0.2s;
    }
    
    .nav-item:hover {
        background-color: #f0f0f0;
    }
    
    .nav-item.active {
        background-color: #e3f2fd;
        color: #1976d2;
        font-weight: bold;
    }
    
    .upload-area {
        border: 2px dashed #ccc;
        border-radius: 0.5rem;
        padding: 2rem;
        text-align: center;
        margin: 1rem 0;
        background: #fafafa;
    }
    
    .upload-area:hover {
        border-color: #999;
        background: #f5f5f5;
    }
    
    .search-container {
        background: white;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
    }
    
    .error-message {
        background: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 0.25rem;
        margin: 1rem 0;
        border: 1px solid #f5c6cb;
    }
    
    .success-message {
        background: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 0.25rem;
        margin: 1rem 0;
        border: 1px solid #c3e6cb;
    }
    
    .info-message {
        background: #d1ecf1;
        color: #0c5460;
        padding: 1rem;
        border-radius: 0.25rem;
        margin: 1rem 0;
        border: 1px solid #bee5eb;
    }
    
    .loading-spinner {
        display: inline-block;
        width: 20px;
        height: 20px;
        border: 3px solid #f3f3f3;
        border-top: 3px solid #3498db;
        border-radius: 50%;
        animation: spin 1s linear infinite;
    }
    
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    .stats-container {
        display: flex;
        gap: 1rem;
        margin: 1rem 0;
    }
    
    .stat-item {
        flex: 1;
        text-align: center;
        padding: 1rem;
        background: white;
        border-radius: 0.5rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
    }
    
    .stat-number {
        font-size: 2rem;
        font-weight: bold;
        color: #1976d2;
    }
    
    .stat-label {
        color: #666;
        font-size: 0.9rem;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )


# Application initialization
def initialize_app():
    """Initialize the application and database."""
    try:
        # Initialize database
        from core.database.connection import init_database

        init_database()

        # Initialize agents
        from agents.base_agent import agent_manager
        from agents.transcription_agent import TranscriptionAgent
        from agents.summarization_agent import SummarizationAgent
        from agents.action_extraction_agent import ActionExtractionAgent

        # Register agents
        agent_manager.register_agent(TranscriptionAgent())
        agent_manager.register_agent(SummarizationAgent())
        agent_manager.register_agent(ActionExtractionAgent())

        # Initialize all agents
        agent_manager.initialize_all_agents()

        logger.info("Application initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        st.error(f"Failed to initialize application: {str(e)}")


# Run the application
if __name__ == "__main__":
    # Initialize application on startup
    if "app_initialized" not in st.session_state:
        initialize_app()
        st.session_state.app_initialized = True

    # Run main application
    main()
