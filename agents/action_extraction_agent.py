"""
Action extraction agent for the AI Meeting Tracker application.
Handles extraction and structuring of action items from meeting transcripts.
"""

import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from langchain.tools import BaseTool
from langchain.prompts import ChatPromptTemplate

from .base_agent import BaseAgent, AgentResult
from core.models.action_item import ActionItemStatus, ActionItemPriority
from config.settings import get_settings


class ActionItemDetectionTool(BaseTool):
    name: str = "action_item_detection"
    description: str = "Detect potential action items and tasks from meeting transcript"

    def _run(self, text: str) -> Dict[str, Any]:
        """Detect action items in text."""
        try:
            # Action item indicators
            action_patterns = [
                r"(?i)\b(will|should|need to|must|has to|ought to|gonna|going to)\b.*?(?=[.!?]|$)",
                r"(?i)\b(action item|task|todo|to do|follow up|follow-up)\b.*?(?=[.!?]|$)",
                r"(?i)\b(assign|assigned|responsible for|in charge of|owner)\b.*?(?=[.!?]|$)",
                r"(?i)\b(deadline|due|by|before|until)\b.*?(?=[.!?]|$)",
                r"(?i)\b(next step|next steps|moving forward|going forward)\b.*?(?=[.!?]|$)",
            ]

            potential_actions = []

            # Split into sentences
            sentences = re.split(r"[.!?]+", text)

            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) < 10:  # Skip very short sentences
                    continue

                for pattern in action_patterns:
                    if re.search(pattern, sentence):
                        potential_actions.append(
                            {
                                "text": sentence,
                                "confidence": self._calculate_confidence(sentence),
                                "pattern_matched": pattern,
                            }
                        )
                        break

            # Remove duplicates and sort by confidence
            seen_texts = set()
            unique_actions = []
            for action in potential_actions:
                if action["text"] not in seen_texts:
                    seen_texts.add(action["text"])
                    unique_actions.append(action)

            unique_actions.sort(key=lambda x: x["confidence"], reverse=True)

            return {
                "potential_actions": unique_actions[:20],  # Top 20 potential actions
                "total_detected": len(unique_actions),
                "high_confidence_count": len(
                    [a for a in unique_actions if a["confidence"] > 0.7]
                ),
            }
        except Exception as e:
            return {"error": str(e)}

    def _calculate_confidence(self, sentence: str) -> float:
        """Calculate confidence score for action item."""
        confidence = 0.0
        sentence_lower = sentence.lower()

        # High confidence indicators
        high_conf_words = [
            "will",
            "action",
            "task",
            "assign",
            "deadline",
            "due",
            "responsible",
        ]
        for word in high_conf_words:
            if word in sentence_lower:
                confidence += 0.2

        # Medium confidence indicators
        med_conf_words = ["should", "need", "must", "follow up", "next step"]
        for word in med_conf_words:
            if word in sentence_lower:
                confidence += 0.15

        # Presence of person names/roles
        if re.search(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", sentence) or any(
            role in sentence_lower for role in ["manager", "lead", "team", "developer"]
        ):
            confidence += 0.1

        # Time references
        if re.search(
            r"\b(today|tomorrow|next week|by \w+|before \w+)\b", sentence_lower
        ):
            confidence += 0.15

        return min(confidence, 1.0)

    async def _arun(self, text: str) -> Dict[str, Any]:
        """Async version of action item detection."""
        return self._run(text)


class PersonAssignmentTool(BaseTool):
    name: str = "person_assignment"
    description: str = (
        "Extract person assignments and responsibilities from action items"
    )

    def _run(
        self, action_items: List[str], participants: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Extract person assignments from action items."""
        try:
            assignments = []
            participants = participants or []

            for action_text in action_items:
                assignment = self._extract_assignment(action_text, participants)
                if assignment:
                    assignments.append(assignment)

            return {
                "assignments": assignments,
                "unassigned_count": len(
                    [a for a in assignments if not a.get("assigned_to")]
                ),
                "assigned_count": len([a for a in assignments if a.get("assigned_to")]),
            }
        except Exception as e:
            return {"error": str(e)}

    def _extract_assignment(
        self, text: str, participants: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Extract assignment information from action item text."""
        text_lower = text.lower()

        # Look for explicit assignment patterns
        assignment_patterns = [
            r"(?i)(.*?)\s+(will|should)\s+(.*)",
            r"(?i)(assign|assigned to|responsibility of)\s+([A-Za-z\s]+)",
            r"(?i)([A-Za-z\s]+)\s+(is responsible for|will handle|will do)",
            r"(?i)([A-Za-z\s]+)\s+(needs? to|has to|must)",
        ]

        assigned_to = None
        task_description = text

        # Try to match participants
        for participant in participants:
            if participant.lower() in text_lower:
                assigned_to = participant
                break

        # Try pattern matching
        if not assigned_to:
            for pattern in assignment_patterns:
                match = re.search(pattern, text)
                if match:
                    potential_name = match.group(1).strip() if match.group(1) else None
                    if (
                        potential_name and len(potential_name.split()) <= 3
                    ):  # Likely a name
                        assigned_to = potential_name
                    break

        return {
            "original_text": text,
            "assigned_to": assigned_to,
            "task_description": task_description,
        }

    async def _arun(
        self, action_items: List[str], participants: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Async version of person assignment extraction."""
        return self._run(action_items, participants)


class DeadlineExtractionTool(BaseTool):
    name: str = "deadline_extraction"
    description: str = "Extract deadlines and time references from action items"

    def _run(self, action_items: List[str]) -> Dict[str, Any]:
        """Extract deadlines from action items."""
        try:
            deadlines = []

            for action_text in action_items:
                deadline_info = self._extract_deadline(action_text)
                deadlines.append(
                    {
                        "text": action_text,
                        "deadline": deadline_info["deadline"],
                        "deadline_text": deadline_info["deadline_text"],
                        "urgency": deadline_info["urgency"],
                    }
                )

            return {
                "deadline_extractions": deadlines,
                "items_with_deadlines": len([d for d in deadlines if d["deadline"]]),
                "urgent_items": len([d for d in deadlines if d["urgency"] == "high"]),
            }
        except Exception as e:
            return {"error": str(e)}

    def _extract_deadline(self, text: str) -> Dict[str, Any]:
        """Extract deadline from action item text."""
        text_lower = text.lower()
        deadline = None
        deadline_text = None
        urgency = "medium"

        # Time patterns
        time_patterns = [
            (r"(?i)\btoday\b", 0, "high"),
            (r"(?i)\btomorrow\b", 1, "high"),
            (r"(?i)\bthis week\b", 7, "medium"),
            (r"(?i)\bnext week\b", 14, "medium"),
            (r"(?i)\bby friday\b", self._days_until_friday(), "medium"),
            (r"(?i)\bby (\w+day)\b", 7, "medium"),  # Generic weekday
            (r"(?i)\bin (\d+) days?\b", lambda m: int(m.group(1)), "medium"),
            (r"(?i)\bwithin (\d+) weeks?\b", lambda m: int(m.group(1)) * 7, "low"),
            (r"(?i)\bby (\w+ \d+)\b", 30, "medium"),  # e.g., "by March 15"
            (r"(?i)\basap\b", 0, "high"),
            (r"(?i)\burgent\b", 1, "high"),
            (r"(?i)\bpriority\b", 3, "high"),
        ]

        for pattern, days_offset, pattern_urgency in time_patterns:
            match = re.search(pattern, text)
            if match:
                if callable(days_offset):
                    try:
                        days = days_offset(match)
                    except:
                        days = 7
                else:
                    days = days_offset

                deadline = datetime.now() + timedelta(days=days)
                deadline_text = match.group(0)
                urgency = pattern_urgency
                break

        return {
            "deadline": deadline.isoformat() if deadline else None,
            "deadline_text": deadline_text,
            "urgency": urgency,
        }

    def _days_until_friday(self) -> int:
        """Calculate days until Friday."""
        today = datetime.now().weekday()  # Monday is 0
        days_until_friday = (4 - today) % 7  # Friday is 4
        return days_until_friday if days_until_friday > 0 else 7

    async def _arun(self, action_items: List[str]) -> Dict[str, Any]:
        """Async version of deadline extraction."""
        return self._run(action_items)


class ActionExtractionAgent(BaseAgent):
    """Agent responsible for extracting and structuring action items."""

    def __init__(self):
        super().__init__(
            name="action_extraction_agent",
            description="Extracts and structures action items from meeting transcripts",
        )

    def _create_tools(self) -> List[BaseTool]:
        """Create tools for action extraction agent."""
        return [
            ActionItemDetectionTool(),
            PersonAssignmentTool(),
            DeadlineExtractionTool(),
        ]

    def _create_prompt(self) -> ChatPromptTemplate:
        """Create prompt template for action extraction agent."""
        system_message = """
You are an action extraction agent responsible for identifying and structuring action items from meeting transcripts.
Your role is to find actionable tasks, assignments, and commitments made during meetings.

Your tasks include:
1. Detecting potential action items and tasks
2. Identifying who is responsible for each action
3. Extracting deadlines and time commitments
4. Categorizing actions by priority and urgency
5. Structuring action items with all relevant details

You have access to the following tools:
- action_item_detection: Find potential action items in transcript
- person_assignment: Extract person assignments and responsibilities
- deadline_extraction: Extract deadlines and time references

For each transcript, you should:
1. First detect all potential action items using action_item_detection
2. Then analyze assignments using person_assignment tool
3. Extract deadline information using deadline_extraction
4. Create structured action items with:
   - Clear task description
   - Assigned person (if identified)
   - Deadline (if mentioned)
   - Priority level
   - Context from the meeting

Focus on extracting concrete, actionable tasks rather than general discussion points.
Be conservative - only extract items that represent clear commitments or assignments.
"""
        return self._create_base_prompt(system_message)

    async def process(self, input_data: Dict[str, Any]) -> AgentResult:
        """Process action extraction request."""
        # Validate input
        if not self.validate_input(input_data, ["transcript"]):
            return self.format_error_result("Missing required field: transcript")

        transcript = input_data["transcript"]
        participants = input_data.get("participants", [])
        meeting_metadata = input_data.get("meeting_metadata", {})

        if not transcript.strip():
            return self.format_error_result("Empty transcript provided")

        # Prepare input for agent
        agent_input = f"""
Extract action items from the following meeting transcript:

MEETING INFORMATION:
- Participants: {', '.join(participants) if participants else 'Not specified'}
- Meeting Type: {meeting_metadata.get('type', 'Regular meeting')}
- Date: {meeting_metadata.get('date', 'Not specified')}

TRANSCRIPT:
{transcript}

Please process this transcript step by step:
1. Use action_item_detection to find all potential action items
2. Use person_assignment to identify who is responsible for each item
3. Use deadline_extraction to find deadlines and time commitments
4. Create a structured list of action items with the following information for each:
   - Task description (clear and actionable)
   - Assigned person (if identified)
   - Deadline (if mentioned)
   - Priority (high/medium/low based on urgency indicators)
   - Context snippet from the meeting
   - Confidence score (how certain you are this is an action item)

Only include items that represent clear commitments, tasks, or follow-up actions.
Exclude general discussion points or vague statements.
"""

        # Execute agent
        result = await self._execute_agent(agent_input)

        if result.success:
            # Extract structured action items data
            action_items_data = self._extract_action_items_data(
                result.data, transcript, participants
            )
            result.data = action_items_data

        return result

    def _extract_action_items_data(
        self, agent_output: Dict[str, Any], transcript: str, participants: List[str]
    ) -> Dict[str, Any]:
        """Extract structured action items data from agent output."""
        try:
            output_text = agent_output.get("output", "")

            # Parse the output to extract action items
            # This is a simplified version - would be enhanced to properly parse LLM output
            action_items = self._parse_action_items_from_output(output_text)

            return {
                "action_items": action_items,
                "total_items": len(action_items),
                "assigned_items": len(
                    [item for item in action_items if item.get("assigned_to")]
                ),
                "items_with_deadlines": len(
                    [item for item in action_items if item.get("deadline")]
                ),
                "high_priority_items": len(
                    [item for item in action_items if item.get("priority") == "high"]
                ),
                "metadata": {
                    "transcript_length": len(transcript),
                    "participants_count": len(participants),
                    "extraction_confidence": self._calculate_overall_confidence(
                        action_items
                    ),
                },
            }
        except Exception as e:
            return {
                "action_items": [],
                "total_items": 0,
                "error": str(e),
                "metadata": {"processing_error": True},
            }

    def _parse_action_items_from_output(self, output_text: str) -> List[Dict[str, Any]]:
        """Parse action items from agent output text."""
        # This is a simplified parser - would be enhanced for production
        action_items = []

        # Look for structured patterns in the output
        lines = output_text.split("\n")
        current_item = {}

        for line in lines:
            line = line.strip()
            if not line:
                if current_item:
                    action_items.append(current_item)
                    current_item = {}
                continue

            # Simple pattern matching for structured output
            if line.startswith("- Task:") or line.startswith("Task:"):
                current_item["description"] = (
                    line.replace("- Task:", "").replace("Task:", "").strip()
                )
            elif line.startswith("- Assigned:") or line.startswith("Assigned:"):
                current_item["assigned_to"] = (
                    line.replace("- Assigned:", "").replace("Assigned:", "").strip()
                )
            elif line.startswith("- Deadline:") or line.startswith("Deadline:"):
                current_item["deadline"] = (
                    line.replace("- Deadline:", "").replace("Deadline:", "").strip()
                )
            elif line.startswith("- Priority:") or line.startswith("Priority:"):
                current_item["priority"] = (
                    line.replace("- Priority:", "")
                    .replace("Priority:", "")
                    .strip()
                    .lower()
                )

        # Add final item
        if current_item:
            action_items.append(current_item)

        # Set defaults for missing fields
        for item in action_items:
            item.setdefault("description", "Action item")
            item.setdefault("assigned_to", None)
            item.setdefault("deadline", None)
            item.setdefault("priority", "medium")
            item.setdefault("status", ActionItemStatus.NOT_STARTED.value)
            item.setdefault("confidence", 0.8)

        return action_items

    def _calculate_overall_confidence(
        self, action_items: List[Dict[str, Any]]
    ) -> float:
        """Calculate overall confidence score for extracted action items."""
        if not action_items:
            return 0.0

        total_confidence = sum(item.get("confidence", 0.5) for item in action_items)
        return total_confidence / len(action_items)

    async def extract_action_items(
        self, transcript: str, participants: Optional[List[str]] = None, **kwargs
    ) -> AgentResult:
        """Convenience method to extract action items from transcript."""
        input_data = {
            "transcript": transcript,
            "participants": participants or [],
            **kwargs,
        }
        return await self.process(input_data)

    def get_action_item_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get templates for different types of action items."""
        return {
            "task": {
                "description": "",
                "assigned_to": None,
                "deadline": None,
                "priority": ActionItemPriority.MEDIUM.value,
                "status": ActionItemStatus.NOT_STARTED.value,
                "estimated_hours": None,
                "tags": [],
            },
            "follow_up": {
                "description": "",
                "assigned_to": None,
                "deadline": None,
                "priority": ActionItemPriority.LOW.value,
                "status": ActionItemStatus.NOT_STARTED.value,
                "estimated_hours": 1,
                "tags": ["follow-up"],
            },
            "urgent": {
                "description": "",
                "assigned_to": None,
                "deadline": None,
                "priority": ActionItemPriority.URGENT.value,
                "status": ActionItemStatus.NOT_STARTED.value,
                "estimated_hours": None,
                "tags": ["urgent"],
            },
        }
