"""
Summarization agent for the AI Meeting Tracker application.
Handles meeting transcript summarization using LangChain.
"""

from typing import Dict, Any, List, Optional
from langchain.tools import BaseTool
from langchain.prompts import ChatPromptTemplate
from langchain.chains.summarize import load_summarize_chain
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain_google_genai import ChatGoogleGenerativeAI

from .base_agent import BaseAgent, AgentResult
from config.settings import get_settings


class TextSplitterTool(BaseTool):
    name: str = "text_splitter"
    description: str = "Split long text into smaller chunks for processing"

    def _run(
        self, text: str, chunk_size: int = 4000, chunk_overlap: int = 200
    ) -> Dict[str, Any]:
        """Split text into chunks."""
        try:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                separators=["\n\n", "\n", ". ", " ", ""],
            )

            chunks = splitter.split_text(text)

            return {
                "chunks": chunks,
                "num_chunks": len(chunks),
                "total_length": len(text),
                "average_chunk_length": (
                    sum(len(chunk) for chunk in chunks) / len(chunks) if chunks else 0
                ),
            }
        except Exception as e:
            return {"error": str(e)}

    async def _arun(
        self, text: str, chunk_size: int = 4000, chunk_overlap: int = 200
    ) -> Dict[str, Any]:
        """Async version of text splitting."""
        return self._run(text, chunk_size, chunk_overlap)


class KeyPointsExtractionTool(BaseTool):
    name: str = "key_points_extraction"
    description: str = "Extract key points and main topics from meeting transcript"

    def _run(self, text: str) -> Dict[str, Any]:
        """Extract key points from text."""
        try:
            # Simple keyword-based extraction (can be enhanced with NLP)
            keywords = [
                "decided",
                "agreed",
                "action",
                "task",
                "follow up",
                "next steps",
                "deadline",
                "responsible",
                "assign",
                "deliverable",
                "milestone",
                "issue",
                "problem",
                "solution",
                "proposal",
                "recommendation",
            ]

            sentences = text.split(". ")
            key_sentences = []

            for sentence in sentences:
                sentence_lower = sentence.lower()
                if any(keyword in sentence_lower for keyword in keywords):
                    key_sentences.append(sentence.strip())

            # Extract potential action items
            action_indicators = ["will", "should", "need to", "must", "action", "task"]
            action_sentences = []

            for sentence in sentences:
                sentence_lower = sentence.lower()
                if any(indicator in sentence_lower for indicator in action_indicators):
                    action_sentences.append(sentence.strip())

            return {
                "key_points": key_sentences[:10],  # Top 10 key points
                "potential_actions": action_sentences[:15],  # Top 15 potential actions
                "total_sentences": len(sentences),
                "key_sentence_ratio": (
                    len(key_sentences) / len(sentences) if sentences else 0
                ),
            }
        except Exception as e:
            return {"error": str(e)}

    async def _arun(self, text: str) -> Dict[str, Any]:
        """Async version of key points extraction."""
        return self._run(text)


class MeetingStructureTool(BaseTool):
    name: str = "meeting_structure"
    description: str = (
        "Identify meeting structure, agenda items, and discussion sections"
    )

    def _run(self, text: str, agenda: Optional[str] = None) -> Dict[str, Any]:
        """Identify meeting structure."""
        try:
            # Look for common meeting patterns
            section_indicators = [
                "agenda",
                "introduction",
                "review",
                "discussion",
                "action items",
                "next steps",
                "questions",
                "q&a",
                "wrap up",
                "closing",
            ]

            # Split text into paragraphs
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

            # Identify sections
            sections = []
            current_section = {"title": "Opening", "content": [], "start_index": 0}

            for i, paragraph in enumerate(paragraphs):
                paragraph_lower = paragraph.lower()

                # Check if this paragraph indicates a new section
                section_found = False
                for indicator in section_indicators:
                    if indicator in paragraph_lower and len(paragraph) < 200:
                        # End current section
                        current_section["content"] = paragraphs[
                            current_section["start_index"] : i
                        ]
                        current_section["end_index"] = i
                        sections.append(current_section)

                        # Start new section
                        current_section = {
                            "title": (
                                paragraph[:100] + "..."
                                if len(paragraph) > 100
                                else paragraph
                            ),
                            "content": [],
                            "start_index": i + 1,
                        }
                        section_found = True
                        break

            # Add final section
            if current_section["start_index"] < len(paragraphs):
                current_section["content"] = paragraphs[
                    current_section["start_index"] :
                ]
                current_section["end_index"] = len(paragraphs)
                sections.append(current_section)

            # Extract timing information if available
            time_patterns = ["at", "around", "by", "before", "after"]
            time_references = []
            for paragraph in paragraphs:
                for pattern in time_patterns:
                    if pattern + " " in paragraph.lower():
                        # This is a simplified extraction
                        time_references.append(paragraph[:200])
                        break

            return {
                "sections": [
                    {
                        "title": section["title"],
                        "content_length": len(" ".join(section["content"])),
                        "paragraph_count": len(section["content"]),
                    }
                    for section in sections
                ],
                "total_sections": len(sections),
                "time_references": time_references[:5],  # Top 5 time references
                "structured_content": sections,
            }
        except Exception as e:
            return {"error": str(e)}

    async def _arun(self, text: str, agenda: Optional[str] = None) -> Dict[str, Any]:
        """Async version of meeting structure identification."""
        return self._run(text, agenda)


class SummarizationAgent(BaseAgent):
    """Agent responsible for summarizing meeting transcripts."""

    def __init__(self):
        super().__init__(
            name="summarization_agent",
            description="Summarizes meeting transcripts and extracts key insights",
        )

    def _create_tools(self) -> List[BaseTool]:
        """Create tools for summarization agent."""
        return [TextSplitterTool(), KeyPointsExtractionTool(), MeetingStructureTool()]

    def _create_prompt(self) -> ChatPromptTemplate:
        """Create prompt template for summarization agent."""
        system_message = """
You are a meeting summarization agent responsible for creating comprehensive, structured meeting summaries.
Your role is to analyze meeting transcripts and create professional meeting minutes.

Your tasks include:
1. Analyzing the meeting structure and flow
2. Extracting key discussion points and decisions
3. Identifying action items and next steps
4. Creating a professional summary
5. Highlighting important decisions and outcomes

You have access to the following tools:
- text_splitter: Split long transcripts into manageable chunks
- key_points_extraction: Extract important points and potential actions
- meeting_structure: Identify meeting sections and structure

For each meeting transcript, you should:
1. First analyze the structure using meeting_structure tool
2. Extract key points using key_points_extraction tool
3. If the transcript is long, use text_splitter to process it in chunks
4. Create a comprehensive summary that includes:
   - Meeting overview and purpose
   - Key discussion points
   - Decisions made
   - Action items identified
   - Next steps
   - Important deadlines mentioned

Format your response as a structured meeting summary with clear sections and bullet points where appropriate.
Focus on actionable information and important decisions.
"""
        return self._create_base_prompt(system_message)

    async def process(self, input_data: Dict[str, Any]) -> AgentResult:
        """Process summarization request."""
        # Validate input
        if not self.validate_input(input_data, ["transcript"]):
            return self.format_error_result("Missing required field: transcript")

        transcript = input_data["transcript"]
        meeting_metadata = input_data.get("meeting_metadata", {})

        if not transcript.strip():
            return self.format_error_result("Empty transcript provided")

        # Prepare input for agent
        agent_input = f"""
Please create a comprehensive summary for the following meeting transcript:

MEETING METADATA:
- Title: {meeting_metadata.get('title', 'Meeting')}
- Date: {meeting_metadata.get('date', 'Not specified')}
- Duration: {meeting_metadata.get('duration', 'Not specified')}
- Participants: {meeting_metadata.get('participants', 'Not specified')}
- Agenda: {meeting_metadata.get('agenda', 'Not specified')}

TRANSCRIPT:
{transcript}

Please analyze this transcript step by step:
1. First, identify the meeting structure and main sections
2. Extract key points and potential action items
3. If the transcript is very long (over 4000 characters), split it into chunks for analysis
4. Create a professional meeting summary with the following sections:
   - Executive Summary
   - Key Discussion Points
   - Decisions Made
   - Action Items
   - Next Steps
   - Important Dates/Deadlines

Focus on creating actionable and well-organized meeting minutes.
"""

        # Execute agent
        result = await self._execute_agent(agent_input)

        if result.success:
            # Extract structured summary data
            summary_data = self._extract_summary_data(
                result.data, transcript, meeting_metadata
            )
            result.data = summary_data

        return result

    def _extract_summary_data(
        self, agent_output: Dict[str, Any], transcript: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract structured summary data from agent output."""
        try:
            output_text = agent_output.get("output", "")

            # Parse the summary into structured sections
            # This is a simplified version - would be enhanced to properly parse the LLM output
            return {
                "summary": output_text,
                "executive_summary": self._extract_section(
                    output_text, "Executive Summary"
                ),
                "key_points": self._extract_section(
                    output_text, "Key Discussion Points"
                ),
                "decisions": self._extract_section(output_text, "Decisions Made"),
                "action_items": self._extract_section(output_text, "Action Items"),
                "next_steps": self._extract_section(output_text, "Next Steps"),
                "metadata": {
                    "original_transcript_length": len(transcript),
                    "summary_length": len(output_text),
                    "compression_ratio": (
                        len(output_text) / len(transcript) if transcript else 0
                    ),
                    "meeting_metadata": metadata,
                },
            }
        except Exception as e:
            return {
                "summary": agent_output.get("output", ""),
                "error": str(e),
                "metadata": {"processing_error": True},
            }

    def _extract_section(self, text: str, section_name: str) -> str:
        """Extract a specific section from the summary text."""
        try:
            lines = text.split("\n")
            in_section = False
            section_content = []

            for line in lines:
                if section_name.lower() in line.lower() and (
                    ":" in line or "#" in line
                ):
                    in_section = True
                    continue
                elif in_section and (
                    line.startswith("#")
                    or any(
                        header in line.lower()
                        for header in [
                            "summary",
                            "points",
                            "decisions",
                            "action",
                            "next",
                            "dates",
                        ]
                    )
                ):
                    break
                elif in_section:
                    section_content.append(line)

            return "\n".join(section_content).strip()
        except:
            return ""

    async def summarize_meeting(
        self, transcript: str, meeting_metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """Convenience method to summarize a meeting using LangChain's summarize chain."""
        try:
            input_data = {
                "transcript": transcript,
                "meeting_metadata": meeting_metadata or {},
            }

            # First try standard agent-based approach
            result = await self.process(input_data)

            # If that succeeds, return it
            if result.success:
                return result

            # If it fails, fall back to direct LangChain summarization chain
            logger.info("Falling back to direct LangChain summarization chain")

            # Initialize the LLM
            llm = ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                temperature=settings.llm_temperature,
                google_api_key=settings.google_api_key,
            )

            # Split the text
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=3000, chunk_overlap=200
            )

            # Create documents
            docs = [
                Document(page_content=chunk)
                for chunk in text_splitter.split_text(transcript)
            ]

            # Create and run the chain
            chain = load_summarize_chain(llm, chain_type="map_reduce")
            summary = chain.run(docs)

            # Return successful result
            return AgentResult(
                success=True,
                message="Meeting summarized successfully using LangChain chain",
                data={"summary": summary, "method": "langchain_summarize_chain"},
            )

        except Exception as e:
            logger.error(f"Error in summarize_meeting: {e}")
            return self.format_error_result(f"Failed to summarize meeting: {str(e)}")
