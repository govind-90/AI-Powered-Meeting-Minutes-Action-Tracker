"""
Transcription agent for the AI Meeting Tracker application.
Handles audio/video transcription and processing.
"""

import os
import tempfile
from typing import Dict, Any, List, Optional
import whisper
import librosa
from pydub import AudioSegment
from langchain.tools import BaseTool, tool
from langchain.prompts import ChatPromptTemplate

from .base_agent import BaseAgent, AgentResult
from utils.file_utils import get_file_extension, is_audio_file, is_video_file
from config.settings import get_settings

# Initialize logger
import logging
logger = logging.getLogger(__name__)
settings = get_settings()  # Get settings at module level

# -----------------------------------------------------------------------------
# Standalone function for transcription to avoid class attribute issues
# ----------------------------------------------------------------------------

def transcribe_audio_file(file_path: str, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Transcribe an audio file using Whisper model.
    This is a standalone function to avoid class attribute issues.
    
    Args:
        file_path: Path to audio file
        language: Optional language code
        
    Returns:
        Transcription result
    """
    try:
        # Load model each time to avoid state issues
        model = whisper.load_model(settings.whisper_model)
        
        # Get default language if none specified
        default_language = settings.transcription_language
        
        # Transcribe with Whisper
        result = model.transcribe(
            file_path,
            language=language or default_language,
            verbose=False,
        )
        
        # Extract segments with timestamps
        segments = []
        for segment in result.get("segments", []):
            segments.append({
                "start": segment["start"],
                "end": segment["end"],
                "text": segment["text"].strip(),
                "confidence": segment.get("no_speech_prob", 0.0),
            })
        
        return {
            "text": result["text"],
            "language": result.get("language", "unknown"),
            "segments": segments,
            "duration": result.get("duration", 0),
        }
    except Exception as e:
        logger.error(f"Error in transcription: {e}")
        return {"error": str(e)}


# -----------------------------------------------------------------------------
# Tool classes that don't store state
# ----------------------------------------------------------------------------

class AudioProcessingTool(BaseTool):
    name: str = "audio_processing"
    description: str = "Process audio files to prepare them for transcription"

    def _run(self, file_path: str, chunk_duration: int = 30) -> Dict[str, Any]:
        """Process audio file and return chunks information."""
        try:
            # Load audio file
            audio = AudioSegment.from_file(file_path)

            # Get audio properties
            duration = len(audio) / 1000.0  # Duration in seconds
            sample_rate = audio.frame_rate
            channels = audio.channels

            # Calculate number of chunks
            chunk_duration_ms = chunk_duration * 1000
            num_chunks = int(duration / chunk_duration) + (
                1 if duration % chunk_duration > 0 else 0
            )

            return {
                "duration": duration,
                "sample_rate": sample_rate,
                "channels": channels,
                "num_chunks": num_chunks,
                "chunk_duration": chunk_duration,
                "file_size": os.path.getsize(file_path),
            }
        except Exception as e:
            return {"error": str(e)}

    async def _arun(self, file_path: str, chunk_duration: int = 30) -> Dict[str, Any]:
        """Async version of audio processing."""
        return self._run(file_path, chunk_duration)


class WhisperTranscriptionTool(BaseTool):
    name: str = "whisper_transcription"
    description: str = "Transcribe audio files using Whisper model"
    
    def _run(self, file_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """Transcribe audio file using standalone function to avoid instance attribute issues."""
        return transcribe_audio_file(file_path, language)
    
    async def _arun(self, file_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """Async version of transcription."""
        return self._run(file_path, language)


class TextCleaningTool(BaseTool):
    name: str = "text_cleaning"
    description: str = "Clean and format transcribed text"

    def _run(self, text: str) -> Dict[str, Any]:
        """Clean transcribed text."""
        try:
            # Remove extra whitespace
            cleaned_text = " ".join(text.split())

            # Fix common transcription issues
            replacements = {
                " um ": " ",
                " uh ": " ",
                " ah ": " ",
                "  ": " ",
                " . ": ". ",
                " , ": ", ",
                " ? ": "? ",
                " ! ": "! ",
            }

            for old, new in replacements.items():
                cleaned_text = cleaned_text.replace(old, new)

            # Capitalize first letter of sentences
            sentences = cleaned_text.split(". ")
            capitalized_sentences = [
                sentence[0].upper() + sentence[1:] if sentence else ""
                for sentence in sentences
            ]
            cleaned_text = ". ".join(capitalized_sentences)

            return {
                "cleaned_text": cleaned_text,
                "original_length": len(text),
                "cleaned_length": len(cleaned_text),
                "reduction_percentage": ((len(text) - len(cleaned_text)) / len(text))
                * 100,
            }
        except Exception as e:
            return {"error": str(e)}

    async def _arun(self, text: str) -> Dict[str, Any]:
        """Async version of text cleaning."""
        return self._run(text)


class TranscriptionAgent(BaseAgent):
    """Agent responsible for transcribing audio and video content."""

    def __init__(self):
        super().__init__(
            name="transcription_agent",
            description="Transcribes audio and video files to text using Whisper and other tools",
        )
        # Keep the settings in the TranscriptionAgent class
        self.settings = settings
        self.logger = logger

    def _create_tools(self) -> List[BaseTool]:
        """Create tools for transcription agent."""
        return [AudioProcessingTool(), WhisperTranscriptionTool(), TextCleaningTool()]

    def _create_prompt(self) -> ChatPromptTemplate:
        """Create prompt template for transcription agent."""
        system_message = """
You are a transcription agent responsible for converting audio and video content to text.
Your tasks include:

1. Processing audio/video files to prepare them for transcription
2. Using Whisper model to transcribe speech to text
3. Cleaning and formatting the transcribed text
4. Extracting timestamps and speaker information when available
5. Identifying different speakers and sections in the transcript

You have access to the following tools:
- audio_processing: Process audio files and get metadata
- whisper_transcription: Transcribe audio using Whisper
- text_cleaning: Clean and format transcribed text

Always provide detailed information about the transcription process, including:
- Audio quality and duration
- Confidence scores
- Any issues encountered
- Speaker identification (if multiple speakers detected)

Format your response as a structured summary of the transcription process and results.
"""
        return self._create_base_prompt(system_message)

    async def process(self, input_data: Dict[str, Any]) -> AgentResult:
        """Process transcription request."""
        # Validate input
        if not self.validate_input(input_data, ["file_path"]):
            return self.format_error_result("Missing required field: file_path")

        file_path = input_data["file_path"]

        # Check if file exists
        if not os.path.exists(file_path):
            return self.format_error_result(f"File not found: {file_path}")

        # Determine file type
        if not (is_audio_file(file_path) or is_video_file(file_path)):
            return self.format_error_result("File must be an audio or video file")

        # Prepare input for agent
        agent_input = f"""
Please transcribe the following file: {file_path}

Additional parameters:
- Language: {input_data.get('language', 'auto-detect')}
- Chunk duration: {input_data.get('chunk_duration', 30)} seconds
- Clean text: {input_data.get('clean_text', True)}

Process this file step by step:
1. First, analyze the audio properties using the audio_processing tool
2. Then transcribe the content using whisper_transcription
3. Finally, clean and format the text using text_cleaning
4. Provide a summary of the transcription results
"""

        # Execute agent
        result = await self._execute_agent(agent_input)

        if result.success:
            # Extract structured data from agent result
            transcription_data = self._extract_transcription_data(result.data)
            result.data = transcription_data

        return result

    def _extract_transcription_data(
        self, agent_output: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract structured transcription data from agent output."""
        try:
            # Parse the agent's output to extract transcription results
            output_text = agent_output.get("output", "")

            # This would be enhanced to parse the actual tool outputs
            # For now, return a structured format
            return {
                "transcript": output_text,
                "segments": [],
                "metadata": {
                    "processing_completed": True,
                    "agent_output": agent_output,
                },
            }
        except Exception as e:
            return {
                "transcript": "",
                "segments": [],
                "metadata": {"processing_completed": False, "error": str(e)},
            }

    async def transcribe_file(self, file_path: str, **kwargs) -> AgentResult:
        """Convenience method to transcribe a single file."""
        input_data = {"file_path": file_path, **kwargs}
        return await self.process(input_data)

    async def transcribe_live_audio(self, audio_stream: bytes, **kwargs) -> AgentResult:
        """Transcribe live audio stream."""
        try:
            # Save stream to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                temp_file.write(audio_stream)
                temp_path = temp_file.name

            # Process the temporary file
            result = await self.transcribe_file(temp_path, **kwargs)

            # Clean up temporary file
            os.unlink(temp_path)

            return result
        except Exception as e:
            return self.format_error_result(f"Failed to process live audio: {str(e)}")

    def get_supported_formats(self) -> Dict[str, List[str]]:
        """Get list of supported audio and video formats."""
        return {
            "audio": self.settings.allowed_audio_extensions,
            "video": self.settings.allowed_video_extensions,
        }
       
    def get_supported_formats(self) -> Dict[str, List[str]]:
        """Get list of supported audio and video formats."""
        return {
            "audio": self.settings.allowed_audio_extensions,
            "video": self.settings.allowed_video_extensions,
        }
