"""
Page modules for AI Meeting Minutes Tracker UI.
Includes all individual page views.
"""

from . import dashboard
from . import upload
from . import live_meeting
from . import meeting_history
from . import action_items
from . import search
from . import login

# Export modules for direct import
__all__ = [
    "dashboard",
    "upload",
    "live_meeting",
    "meeting_history",
    "action_items",
    "search",
    "login",
]
