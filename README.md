# AI Meeting Minutes Tracker

## Overview

AI Meeting Minutes Tracker is an end-to-end platform for transcribing, summarizing, analyzing, and managing meeting content using state-of-the-art AI models. It automates the process of generating meeting minutes, extracting action items, assigning tasks, and providing semantic search over meeting data. The system is modular, extensible, and designed for teams seeking to streamline meeting productivity.

---

## Features

- **Audio/Video Transcription**: Converts meeting recordings to text using Whisper.
- **Summarization**: Generates concise meeting summaries with Google Gemini.
- **Action Item Extraction**: Identifies and tracks actionable tasks from discussions.
- **Task Assignment**: Assigns action items to participants.
- **Semantic Search**: Pinecone-powered vector search for meetings, summaries, and action items.
- **Evaluation Pipeline**: RAGAS and DeepEval integration for LLM output quality.
- **User Authentication**: Secure login and role-based access.
- **Interactive UI**: Streamlit-based dashboard with tab navigation (no sidebar).
- **Data Export**: Export meeting minutes and action items in various formats.
- **Notification System**: Email notifications for assigned tasks.
- **Database Management**: SQLAlchemy ORM with Alembic migrations.
- **Audio/Video Processing**: Supports multiple formats via Pydub, Librosa, MoviePy.
- **Logging & Monitoring**: Loguru and Prometheus integration.

---

## Architecture

- **Backend**: Python 3.10+, modular service/agent structure.
- **Frontend**: Streamlit UI (tab-based navigation).
- **Database**: SQLite (default), extensible to other RDBMS via SQLAlchemy.
- **Vector Store**: Pinecone (direct API integration).
- **AI/ML**: Whisper, Google Gemini, Transformers, Sentence Transformers.
- **Evaluation**: RAGAS, DeepEval, Datasets.

---

## Directory Structure

```
main.py
requirements.txt
agents/                # AI agents for transcription, summarization, action extraction, etc.
config/                # Configuration, settings, logging, database
core/                  # Auth, database connection, models
services/              # Service layer (embedding, vector, meeting, notification, etc.)
data/                  # SQLite DB, exports, uploads, templates
ui/                    # Streamlit UI (apps, pages, components, utils)
evaluations/           # LLM evaluation pipeline
integrations/          # External integrations (Google Meet, Zoom, YouTube mocks)
logs/                  # Log files
scripts/               # Utility scripts (init, migrate, seed, backup)
tests/                 # Unit and integration tests
utils/                 # Utility functions (file, date, text, validation)
```

---

## Setup & Installation

1. **Clone the repository**
   ```sh
git clone <repo-url>
cd AI_Meeting_Minutes_Tracker
   ```
2. **Create and activate a virtual environment**
   ```sh
python -m venv venv
venv\Scripts\activate  # On Windows
# or
source venv/bin/activate  # On Unix/Mac
   ```
3. **Install dependencies**
   ```sh
pip install -r requirements.txt
   ```
4. **Configure environment variables**
   - Copy `.env.example` to `.env` and fill in required API keys (Pinecone, Google Gemini, etc.)
5. **Initialize the database**
   ```sh
python scripts/init_db.py
   ```
6. **Run the application**
   ```sh
streamlit run ui/apps.py
   ```

---

## Usage

- **Upload Meeting**: Upload audio/video files for transcription and analysis.
- **Dashboard**: View meeting summaries, action items, and statistics.
- **Meeting History**: Browse past meetings and search content semantically.
- **Action Items**: Track, assign, and mark tasks as complete.
- **Export**: Download meeting minutes and action items.

---

## Configuration

- **Environment Variables**: Set in `.env` (API keys, DB path, etc.)
- **Database**: Default is SQLite; can be switched via SQLAlchemy URI.
- **Vector Store**: Pinecone API key and environment required.

---

## Key Dependencies

- Python 3.10+
- Streamlit
- SQLAlchemy
- Pinecone
- LangChain
- Whisper
- Google Generative AI
- Transformers
- Pydub, Librosa, MoviePy
- RAGAS, DeepEval
- Plotly, Pandas, Numpy
- Loguru, Prometheus

---

## Testing

- Run all tests:
  ```sh
pytest
  ```
- Test database migrations, evaluation pipeline, and UI components as needed.

---

## Contributing

1. Fork the repo and create your branch.
2. Commit your changes and open a pull request.
3. Ensure all tests pass and code is formatted (Black, Flake8, Mypy).

---

## License

This project is licensed under the MIT License.

---

## Acknowledgements

- OpenAI Whisper
- Google Gemini
- Pinecone
- LangChain
- Streamlit
- RAGAS, DeepEval
