"""
Configuration settings for the AI Meeting Tracker application.
Handles environment variables and application configuration.
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application Settings
    app_name: str = Field(default="AI Meeting Tracker", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    secret_key: str = Field(env="SECRET_KEY")

    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./data/meeting_tracker.db", env="DATABASE_URL"
    )
    database_echo: bool = Field(default=False, env="DATABASE_ECHO")

    # Google Gemini API
    google_api_key: str = Field(env="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-pro", env="GEMINI_MODEL")
    gemini_embedding_model: str = Field(
        default="models/embedding-001", env="GEMINI_EMBEDDING_MODEL"
    )

    # Pinecone Configuration
    pinecone_api_key: str = Field(env="PINECONE_API_KEY")
    pinecone_environment: str = Field(env="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = Field(
        default="meeting-embeddings", env="PINECONE_INDEX_NAME"
    )
    pinecone_dimension: int = Field(default=768, env="PINECONE_DIMENSION")

    # Email Configuration
    smtp_server: str = Field(default="smtp.gmail.com", env="SMTP_SERVER")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_username: str = Field(env="SMTP_USERNAME")
    smtp_password: str = Field(env="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(default=True, env="SMTP_USE_TLS")
    from_email: str = Field(env="FROM_EMAIL")

    # File Upload Settings
    max_upload_size: str = Field(default="100MB", env="MAX_UPLOAD_SIZE")
    allowed_audio_extensions: str = Field(
        default="mp3,wav,m4a,flac", env="ALLOWED_AUDIO_EXTENSIONS"
    )
    allowed_video_extensions: str = Field(
        default="mp4,avi,mkv,mov", env="ALLOWED_VIDEO_EXTENSIONS"
    )
    allowed_text_extensions: str = Field(
        default="txt,pdf,docx", env="ALLOWED_TEXT_EXTENSIONS"
    )

    # Transcription Settings
    whisper_model: str = Field(default="base", env="WHISPER_MODEL")
    transcription_language: str = Field(default="en", env="TRANSCRIPTION_LANGUAGE")
    chunk_size: int = Field(default=30, env="CHUNK_SIZE")

    # Meeting Settings
    default_meeting_duration: int = Field(default=60, env="DEFAULT_MEETING_DURATION")
    max_participants: int = Field(default=50, env="MAX_PARTICIPANTS")
    timezone: str = Field(default="UTC", env="TIMEZONE")

    # Evaluation Settings
    ragas_metrics: str = Field(
        default="faithfulness,answer_relevancy,context_precision,context_recall",
        env="RAGAS_METRICS",
    )
    deepeval_metrics: str = Field(
        default="answer_relevancy,faithfulness,contextual_precision",
        env="DEEPEVAL_METRICS",
    )
    evaluation_batch_size: int = Field(default=10, env="EVALUATION_BATCH_SIZE")

    # UI Settings
    streamlit_theme: str = Field(default="light", env="STREAMLIT_THEME")
    page_title: str = Field(default="AI Meeting Tracker", env="PAGE_TITLE")
    page_icon: str = Field(default="🎯", env="PAGE_ICON")
    layout: str = Field(default="wide", env="LAYOUT")

    # Integration Settings
    zoom_webhook_url: str = Field(
        default="http://localhost:8000/webhook/zoom", env="ZOOM_WEBHOOK_URL"
    )
    google_meet_api_enabled: bool = Field(default=False, env="GOOGLE_MEET_API_ENABLED")
    youtube_api_key: Optional[str] = Field(default=None, env="YOUTUBE_API_KEY")

    # Security Settings
    password_min_length: int = Field(default=8, env="PASSWORD_MIN_LENGTH")
    session_timeout: int = Field(default=3600, env="SESSION_TIMEOUT")
    max_login_attempts: int = Field(default=5, env="MAX_LOGIN_ATTEMPTS")
    lockout_duration: int = Field(default=900, env="LOCKOUT_DURATION")

    # Performance Settings
    vector_search_top_k: int = Field(default=5, env="VECTOR_SEARCH_TOP_K")
    llm_max_tokens: int = Field(default=4000, env="LLM_MAX_TOKENS")
    llm_temperature: float = Field(default=0.1, env="LLM_TEMPERATURE")
    batch_processing_size: int = Field(default=5, env="BATCH_PROCESSING_SIZE")

    def __post_init_post_parse__(self):
        # Parse comma-separated strings to lists
        self.allowed_audio_extensions = [
            ext.strip().lower() for ext in self.allowed_audio_extensions.split(",")
        ]
        self.allowed_video_extensions = [
            ext.strip().lower() for ext in self.allowed_video_extensions.split(",")
        ]
        self.allowed_text_extensions = [
            ext.strip().lower() for ext in self.allowed_text_extensions.split(",")
        ]
        self.ragas_metrics = [
            metric.strip() for metric in self.ragas_metrics.split(",")
        ]
        self.deepeval_metrics = [
            metric.strip() for metric in self.deepeval_metrics.split(",")
        ]

    @validator("max_upload_size")
    def parse_upload_size(cls, v):
        """Parse upload size and convert to bytes."""
        if isinstance(v, str):
            # Convert MB to bytes for internal use
            if v.upper().endswith("MB"):
                return int(float(v[:-2]) * 1024 * 1024)
            elif v.upper().endswith("GB"):
                return int(float(v[:-2]) * 1024 * 1024 * 1024)
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False


class Paths:
    """Application directory paths."""

    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    UPLOADS_DIR = DATA_DIR / "uploads"
    PROCESSED_DIR = DATA_DIR / "processed"
    EXPORTS_DIR = DATA_DIR / "exports"
    TEMPLATES_DIR = DATA_DIR / "templates"
    LOGS_DIR = BASE_DIR / "logs"

    @classmethod
    def create_directories(cls):
        """Create necessary directories if they don't exist."""
        directories = [
            cls.DATA_DIR,
            cls.UPLOADS_DIR,
            cls.PROCESSED_DIR,
            cls.EXPORTS_DIR,
            cls.TEMPLATES_DIR,
            cls.LOGS_DIR,
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()

# Create necessary directories on import
Paths.create_directories()


def get_settings() -> Settings:
    """Get application settings instance."""
    return settings


def validate_required_settings() -> bool:
    """Validate that all required settings are provided."""
    required_fields = [
        "secret_key",
        "google_api_key",
        "pinecone_api_key",
        "pinecone_environment",
        "smtp_username",
        "smtp_password",
        "from_email",
    ]

    missing_fields = []
    for field in required_fields:
        if not getattr(settings, field, None):
            missing_fields.append(field.upper())

    if missing_fields:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing_fields)}"
        )

    return True


# Validate settings on import
try:
    validate_required_settings()
except ValueError as e:
    print(f"Configuration Error: {e}")
    print("Please check your .env file and ensure all required variables are set.")
    exit(1)
