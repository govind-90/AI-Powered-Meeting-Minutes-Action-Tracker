"""
Database migration script for AI Meeting Minutes Tracker.
Handles schema migrations between versions.
"""

import os
import sys
import logging
from pathlib import Path
import argparse
import json
from datetime import datetime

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
from config.settings import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Migration version file path
MIGRATIONS_DIR = Path(__file__).parent.parent / "migrations"
VERSION_FILE = MIGRATIONS_DIR / "version.json"


def get_current_version() -> str:
    """Get current database version."""
    if not VERSION_FILE.exists():
        return "0.0.0"

    try:
        with open(VERSION_FILE, "r") as f:
            version_data = json.load(f)
            return version_data.get("version", "0.0.0")
    except Exception as e:
        logger.error(f"Error reading version file: {e}")
        return "0.0.0"


def update_version(version: str):
    """Update database version."""
    MIGRATIONS_DIR.mkdir(exist_ok=True)

    version_data = {"version": version, "updated_at": datetime.utcnow().isoformat()}

    with open(VERSION_FILE, "w") as f:
        json.dump(version_data, f, indent=2)

    logger.info(f"Updated database version to {version}")


def apply_migrations(target_version: str):
    """Apply database migrations to reach target version."""
    current_version = get_current_version()
    logger.info(f"Current database version: {current_version}")
    logger.info(f"Target database version: {target_version}")

    # Apply migrations
    # For now, this is a stub - in a production system, you would:
    # 1. Find all migration scripts between current_version and target_version
    # 2. Apply them in order
    # 3. Update version after each successful migration

    # Example placeholder for migration logic:
    if current_version == "0.0.0" and target_version == "1.0.0":
        logger.info("Applying initial schema migration...")
        Base.metadata.create_all(bind=engine)
        update_version("1.0.0")
    else:
        logger.info("No migrations needed or available")


def main():
    """Main entry point for database migration script."""
    parser = argparse.ArgumentParser(
        description="Migrate the database for AI Meeting Minutes Tracker"
    )
    parser.add_argument(
        "--version",
        default=get_settings().app_version,
        help="Target version to migrate to",
    )
    args = parser.parse_args()

    try:
        init_database()
        apply_migrations(args.version)
        logger.info("Database migration complete.")
    except Exception as e:
        logger.error(f"Error during database migration: {e}")
        sys.exit(1)
    finally:
        close_database()


if __name__ == "__main__":
    main()
