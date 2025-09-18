"""
LLM service for the AI Meeting Tracker application.
Handles interactions with Google Gemini API for text generation and processing.
"""

import asyncio
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from langchain.callbacks.base import BaseCallbackHandler

from config.settings import get_settings


class TokenCounterCallback(BaseCallbackHandler):
    """Callback to track token usage."""

    def __init__(self):
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0

    def on_llm_start(
        self, serialized: Dict[str, Any], prompts: List[str], **kwargs
    ) -> None:
        """Track prompt tokens."""
        # Approximate token count (4 chars per token average)
        self.prompt_tokens = sum(len(prompt) // 4 for prompt in prompts)

    def on_llm_end(self, response, **kwargs) -> None:
        """Track completion tokens."""
        if hasattr(response, "generations"):
            for generation in response.generations:
                for gen in generation:
                    self.completion_tokens += len(gen.text) // 4
        self.total_tokens = self.prompt_tokens + self.completion_tokens


class LLMService:
    """Service for handling LLM operations with Google Gemini."""

    def __init__(self):
        """Initialize the LLM service."""
        self.settings = get_settings()
        self.logger = logging.getLogger(__name__)
        self._llm = None
        self._initialize_llm()

    def _initialize_llm(self):
        """Initialize the Google Gemini LLM."""
        try:
            self._llm = ChatGoogleGenerativeAI(
                model=self.settings.gemini_model,
                google_api_key=self.settings.google_api_key,
                temperature=self.settings.llm_temperature,
                max_output_tokens=self.settings.llm_max_tokens,
                convert_system_message_to_human=True,
            )
            self.logger.info("LLM service initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize LLM: {e}")
            raise

    async def generate_text(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Generate text using the LLM."""
        try:
            # Create message list
            messages = []
            if system_message:
                messages.append(SystemMessage(content=system_message))
            messages.append(HumanMessage(content=prompt))

            # Create callback for token counting
            callback = TokenCounterCallback()

            # Override settings if provided
            llm_kwargs = {}
            if max_tokens:
                llm_kwargs["max_output_tokens"] = max_tokens
            if temperature is not None:
                llm_kwargs["temperature"] = temperature

            # Create LLM instance with overrides if needed
            llm = self._llm
            if llm_kwargs:
                llm = ChatGoogleGenerativeAI(
                    model=self.settings.gemini_model,
                    google_api_key=self.settings.google_api_key,
                    **llm_kwargs,
                    convert_system_message_to_human=True,
                )

            # Generate response
            start_time = datetime.utcnow()
            response = await llm.ainvoke(messages, callbacks=[callback])
            processing_time = (datetime.utcnow() - start_time).total_seconds()

            return {
                "success": True,
                "content": response.content,
                "usage": {
                    "prompt_tokens": callback.prompt_tokens,
                    "completion_tokens": callback.completion_tokens,
                    "total_tokens": callback.total_tokens,
                },
                "processing_time": processing_time,
                "model": self.settings.gemini_model,
                "metadata": {
                    "temperature": temperature or self.settings.llm_temperature,
                    "max_tokens": max_tokens or self.settings.llm_max_tokens,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            }
        except Exception as e:
            self.logger.error(f"Text generation failed: {e}")
            return {"success": False, "error": str(e), "content": None}

    async def summarize_text(
        self,
        text: str,
        summary_type: str = "comprehensive",
        max_length: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Summarize text content."""
        system_message = f"""
You are an expert at creating {summary_type} summaries. Your task is to summarize the provided text 
while maintaining key information and important details.

Summary requirements:
- Type: {summary_type}
- Focus on actionable information
- Maintain professional tone
- Include key decisions and outcomes
{"- Keep summary under " + str(max_length) + " words" if max_length else ""}
"""

        prompt = f"Please summarize the following text:\n\n{text}"

        return await self.generate_text(
            prompt=prompt,
            system_message=system_message,
            temperature=0.1,  # Low temperature for consistent summaries
        )

    async def extract_action_items(
        self, text: str, participants: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Extract action items from text."""
        participants_text = (
            f"Known participants: {', '.join(participants)}" if participants else ""
        )

        system_message = f"""
You are an expert at extracting action items from meeting transcripts and discussions.
Extract only concrete, actionable tasks that were clearly assigned or committed to.

{participants_text}

For each action item, provide:
1. Task description (clear and specific)
2. Assigned person (if mentioned)
3. Deadline (if mentioned)
4. Priority (high/medium/low)
5. Context snippet from the original text

Format your response as a structured list with clear sections for each action item.
Only include items that represent clear commitments or assignments.
"""

        prompt = f"Extract action items from the following text:\n\n{text}"

        return await self.generate_text(
            prompt=prompt, system_message=system_message, temperature=0.1
        )

    async def analyze_meeting_structure(self, transcript: str) -> Dict[str, Any]:
        """Analyze meeting structure and flow."""
        system_message = """
You are an expert at analyzing meeting structures and identifying key sections.
Analyze the provided transcript and identify:
1. Meeting phases (opening, agenda items, discussions, decisions, closing)
2. Key topics discussed
3. Decision points
4. Participant engagement patterns
5. Meeting effectiveness indicators

Provide a structured analysis with clear sections and insights.
"""

        prompt = f"Analyze the structure of this meeting transcript:\n\n{transcript}"

        return await self.generate_text(
            prompt=prompt, system_message=system_message, temperature=0.2
        )

    async def generate_meeting_minutes(
        self, transcript: str, meeting_metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate professional meeting minutes."""
        metadata_text = "\n".join(
            [
                f"- {key.title()}: {value}"
                for key, value in meeting_metadata.items()
                if value
            ]
        )

        system_message = f"""
You are an expert at creating professional meeting minutes. Create comprehensive meeting minutes 
that include:

1. Meeting Overview (date, attendees, purpose)
2. Agenda Items Discussed
3. Key Discussion Points
4. Decisions Made
5. Action Items with assignments and deadlines
6. Next Steps
7. Next Meeting Information (if mentioned)

Meeting Information:
{metadata_text}

Use a professional, clear format suitable for business documentation.
Focus on actionable outcomes and important decisions.
"""

        prompt = f"Create meeting minutes for the following transcript:\n\n{transcript}"

        return await self.generate_text(
            prompt=prompt, system_message=system_message, temperature=0.1
        )

    async def classify_meeting_content(self, text: str) -> Dict[str, Any]:
        """Classify meeting content and extract metadata."""
        system_message = """
You are an expert at analyzing meeting content and extracting metadata.
Analyze the provided text and classify:

1. Meeting type (standup, planning, review, retrospective, all-hands, etc.)
2. Main topics/themes
3. Urgency level (high/medium/low)
4. Decision complexity (simple/moderate/complex)
5. Follow-up requirements (immediate/short-term/long-term)
6. Key stakeholders mentioned
7. Project/initiative references

Provide a structured classification with confidence scores.
"""

        prompt = f"Classify and analyze the following meeting content:\n\n{text}"

        return await self.generate_text(
            prompt=prompt, system_message=system_message, temperature=0.2
        )

    async def batch_process(
        self, requests: List[Dict[str, Any]], max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """Process multiple LLM requests concurrently."""
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_single_request(request: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                request_type = request.get("type", "generate")

                if request_type == "generate":
                    return await self.generate_text(**request.get("params", {}))
                elif request_type == "summarize":
                    return await self.summarize_text(**request.get("params", {}))
                elif request_type == "extract_actions":
                    return await self.extract_action_items(**request.get("params", {}))
                elif request_type == "analyze_structure":
                    return await self.analyze_meeting_structure(
                        **request.get("params", {})
                    )
                elif request_type == "generate_minutes":
                    return await self.generate_meeting_minutes(
                        **request.get("params", {})
                    )
                elif request_type == "classify_content":
                    return await self.classify_meeting_content(
                        **request.get("params", {})
                    )
                elif request_type == "validate_and_improve":
                    return await self.validate_and_improve_text(
                        **request.get("params", {})
                    )
                else:
                    return {
                        "success": False,
                        "error": f"Unknown request type: {request_type}",
                    }

        try:
            results = await asyncio.gather(
                *[process_single_request(req) for req in requests],
                return_exceptions=True,
            )

            # Handle exceptions
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    processed_results.append(
                        {"success": False, "error": str(result), "request_index": i}
                    )
                else:
                    processed_results.append(result)
            return processed_results
        except Exception as e:
            self.logger.error(f"Batch processing failed: {e}")
            return [{"success": False, "error": str(e)} for _ in requests]

    async def validate_and_improve_text(
        self, text: str, validation_criteria: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate and improve text based on criteria."""
        criteria_text = "\n".join(
            [f"- {key}: {value}" for key, value in validation_criteria.items()]
        )

        system_message = f"""
You are an expert text editor and validator. Review the provided text against these criteria:

{criteria_text}

Provide:
1. Validation results (pass/fail for each criterion)
2. Specific issues found
3. Improved version of the text
4. Explanation of changes made

Focus on clarity, accuracy, and completeness.
"""

        prompt = f"Please validate and improve the following text:\n\n{text}"

        return await self.generate_text(
            prompt=prompt, system_message=system_message, temperature=0.1
        )

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        return {
            "model": self.settings.gemini_model,
            "max_tokens": self.settings.llm_max_tokens,
            "temperature": self.settings.llm_temperature,
            "provider": "Google Gemini",
            "initialized": self._llm is not None,
            "supports_streaming": True,
            "supports_functions": True,
        }

    async def health_check(self) -> Dict[str, Any]:
        """Check LLM service health."""
        try:
            test_response = await self.generate_text(
                prompt="Hello, this is a health check. Please respond with 'OK'.",
                max_tokens=10,
                temperature=0.0,
            )

            is_healthy = test_response.get(
                "success", False
            ) and "OK" in test_response.get("content", "")

            return {
                "healthy": is_healthy,
                "model": self.settings.gemini_model,
                "response_time": test_response.get("processing_time", 0),
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }


# Global LLM service instance
_llm_service = None


def get_llm_service() -> LLMService:
    """Get the global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
