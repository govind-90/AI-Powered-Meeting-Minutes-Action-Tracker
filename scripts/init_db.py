"""
Database initialization script for AI Meeting Minutes Tracker.
Creates tables and initializes the database with default data.
"""

import os
import sys
import logging
from datetime import datetime, timedelta
from pathlib import Path
import argparse

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.exc import SQLAlchemyError
from core.database.connection import (
    init_database,
    get_session,
    close_database,
    Base,
    engine,
)
from core.models.user import User, UserRole
from core.models.team import Team
from core.models.meeting import Meeting, MeetingType
from core.models.action_item import (
    ActionItem,
    ActionItemStatus,
    ActionItemPriority,
    Tag,
)
from core.models.participant import Participant
from core.models.decision import Decision

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_tables():
    """Create database tables."""
    try:
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("Tables created successfully.")
    except SQLAlchemyError as e:
        logger.error(f"Error creating tables: {e}")
        raise


def drop_tables():
    """Drop all database tables."""
    try:
        logger.info("Dropping database tables...")
        Base.metadata.drop_all(bind=engine)
        logger.info("Tables dropped successfully.")
    except SQLAlchemyError as e:
        logger.error(f"Error dropping tables: {e}")
        raise


def seed_default_data():
    """Seed the database with default data."""
    try:
        logger.info("Seeding default data...")
        session = next(get_session())

        # Check if admin user already exists
        admin = session.query(User).filter(User.email == "admin@example.com").first()
        if not admin:
            # Create admin user if doesn't exist
            admin = User(
                username="admin",
                email="admin@example.com",
                full_name="System Administrator",
                role=UserRole.ADMIN,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            admin.set_password(
                "admin123"
            )  # Should be changed immediately in production
            session.add(admin)
            logger.info("Admin user created")
        else:
            logger.info("Admin user already exists")

        # Check if demo user already exists
        demo_user = session.query(User).filter(User.email == "demo@example.com").first()
        if not demo_user:
            # Create demo user if doesn't exist
            demo_user = User(
                username="demo",
                email="demo@example.com",
                full_name="Demo User",
                role=UserRole.MEMBER,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            demo_user.set_password("demo123")
            session.add(demo_user)
            logger.info("Demo user created")
        else:
            logger.info("Demo user already exists")

        session.commit()

        # Check if default team already exists
        default_team = session.query(Team).filter(Team.name == "Demo Team").first()
        if not default_team:
            # Create default team if doesn't exist
            default_team = Team(
                name="Demo Team",
                description="A demonstration team for testing",
                created_by=admin.id,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            session.add(default_team)
            session.commit()
            logger.info("Default team created")

            # Add users to team
            default_team.members.append(admin)
            default_team.members.append(demo_user)
        else:
            logger.info("Default team already exists")
            # Check if users are already in the team
            if admin not in default_team.members:
                default_team.members.append(admin)
            if demo_user not in default_team.members:
                default_team.members.append(demo_user)

        # Check if tags already exist
        existing_tag_names = [tag.name for tag in session.query(Tag).all()]

        # Create default tags if they don't exist
        tags_to_add = []
        tag_data = [
            ("urgent", "#FF0000"),
            ("follow-up", "#FFA500"),
            ("decision", "#0000FF"),
            ("important", "#800080"),
            ("discuss", "#008000"),
        ]

        for name, color in tag_data:
            if name not in existing_tag_names:
                tags_to_add.append(Tag(name=name, color=color))

        if tags_to_add:
            session.add_all(tags_to_add)
            session.commit()
            logger.info(f"{len(tags_to_add)} new tags created")

        # Get all tags (both existing and newly created)
        tags = {tag.name: tag for tag in session.query(Tag).all()}

        # Check if sample meeting already exists
        sample_meeting = (
            session.query(Meeting)
            .filter(
                Meeting.title == "Sample Team Meeting",
                Meeting.team_id == default_team.id,
            )
            .first()
        )

        if not sample_meeting:
            # Create sample meeting if doesn't exist
            sample_meeting = Meeting(
                title="Sample Team Meeting",
                description="This is a sample meeting for demonstration purposes",
                meeting_type=MeetingType.REGULAR,
                start_time=datetime.utcnow(),
                end_time=datetime.utcnow(),
                duration_minutes=60,
                transcript="This is a sample transcript.",
                summary="This is a summary of the sample meeting.",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                creator_id=admin.id,
                team_id=default_team.id,
                agenda="1. Introduction\n2. Project Updates\n3. Action Items\n4. Next Steps",
            )
            session.add(sample_meeting)
            session.commit()
            logger.info("Sample meeting created")

            # Add participants
            participants = [
                Participant(
                    meeting_id=sample_meeting.id, user_id=admin.id, name=admin.full_name
                ),
                Participant(
                    meeting_id=sample_meeting.id,
                    user_id=demo_user.id,
                    name=demo_user.full_name,
                ),
            ]
            session.add_all(participants)

            # Add action items
            action_items = [
                ActionItem(
                    meeting_id=sample_meeting.id,
                    description="Complete project documentation",
                    status=ActionItemStatus.NOT_STARTED,
                    priority=ActionItemPriority.HIGH,
                    assigned_to=demo_user.id,
                    deadline=datetime.utcnow() + timedelta(days=7),
                ),
                ActionItem(
                    meeting_id=sample_meeting.id,
                    description="Schedule next team meeting",
                    status=ActionItemStatus.COMPLETED,
                    priority=ActionItemPriority.MEDIUM,
                    assigned_to=admin.id,
                    completed_at=datetime.utcnow(),
                ),
            ]
            session.add_all(action_items)

            # Add tags to action items
            action_items[0].tags.append(tags["urgent"])
            action_items[1].tags.append(tags["decision"])

            # Add decisions
            decisions = [
                Decision(
                    meeting_id=sample_meeting.id,
                    description="Team agreed to use the new project management software",
                    context="After discussing various options, the team decided to adopt the new PM tool.",
                    timestamp=datetime.utcnow(),
                    created_at=datetime.utcnow(),
                )
            ]
            session.add_all(decisions)

            session.commit()
            logger.info("Sample meeting data added")
        else:
            logger.info("Sample meeting already exists")

        logger.info("Default data seeding completed successfully.")
    except SQLAlchemyError as e:
        logger.error(f"Error seeding default data: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def main():
    """Main entry point for database initialization script."""
    parser = argparse.ArgumentParser(
        description="Initialize the database for AI Meeting Minutes Tracker"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop existing tables before creating new ones",
    )
    parser.add_argument(
        "--seed", action="store_true", help="Seed the database with default data"
    )
    args = parser.parse_args()

    try:
        if args.drop:
            drop_tables()

        create_tables()

        if args.seed:
            seed_default_data()

        logger.info("Database initialization complete.")
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")
        sys.exit(1)
    finally:
        close_database()


if __name__ == "__main__":
    main()
