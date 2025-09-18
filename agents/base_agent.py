"""
Base agent implementation for the AI Meeting Tracker application.
Provides foundation for specialized agents and agent coordination.
"""

import logging
from typing import Dict, Any, List, Optional, Type, Union
from dataclasses import dataclass
import asyncio

from langchain.agents import AgentExecutor
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import BaseTool
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class AgentResult:
    """Result from agent execution."""

    success: bool
    message: str
    data: Dict[str, Any]


class BaseAgent:
    """Base class for all agents in the system."""

    def __init__(self, name: str, description: str):
        """Initialize the base agent."""
        self.name = name
        self.description = description
        self.model = None
        self.agent_executor = None
        self.tools = self._create_tools()
        self.prompt = self._create_prompt()

    def _create_tools(self) -> List[BaseTool]:
        """Create tools for the agent. Override in subclasses."""
        return []

    def _create_prompt(self) -> ChatPromptTemplate:
        """Create prompt template for agent. Override in subclasses."""
        return self._create_base_prompt("You are an AI assistant.")

    def _create_base_prompt(self, system_message: str) -> ChatPromptTemplate:
        """Create a base prompt template with system message."""
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", system_message),
                ("user", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ]
        )
        return prompt

    def initialize(self):
        """Initialize the agent with LLM and tools."""
        try:
            # Initialize model
            self.model = ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                temperature=settings.llm_temperature,
                max_output_tokens=settings.llm_max_tokens,
                google_api_key=settings.google_api_key,
            )

            # Create agent executor
            self.agent_executor = AgentExecutor.from_agent_and_tools(
                agent=self._create_agent(),
                tools=self.tools,
                verbose=settings.debug,
                handle_parsing_errors=True,
                max_iterations=6,
            )

            logger.info(f"Agent '{self.name}' initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize agent '{self.name}': {e}")
            return False

    def _create_agent(self):
        """Create the agent using Gemini model."""
        from langchain.agents import create_openai_functions_agent

        return create_openai_functions_agent(
            llm=self.model, tools=self.tools, prompt=self.prompt
        )

    async def _execute_agent(self, input_text: str) -> AgentResult:
        """Execute agent with input."""
        if not self.agent_executor:
            self.initialize()

        if not self.agent_executor:
            return self.format_error_result(
                f"Agent '{self.name}' is not properly initialized"
            )

        try:
            result = await self.agent_executor.ainvoke({"input": input_text})
            return AgentResult(
                success=True, message="Agent executed successfully", data=result
            )
        except Exception as e:
            logger.error(f"Error executing agent '{self.name}': {e}")
            return self.format_error_result(f"Error executing agent: {str(e)}")

    def validate_input(
        self, input_data: Dict[str, Any], required_fields: List[str]
    ) -> bool:
        """Validate that required fields are present in input data."""
        return all(field in input_data for field in required_fields)

    def format_error_result(self, error_message: str) -> AgentResult:
        """Create an error result."""
        logger.error(f"Agent '{self.name}' error: {error_message}")
        return AgentResult(
            success=False, message=error_message, data={"error": error_message}
        )

    async def process(self, input_data: Dict[str, Any]) -> AgentResult:
        """Process input data. Override in subclasses."""
        return self.format_error_result("Method not implemented")


class AgentManager:
    """Manager for coordinating multiple agents."""

    def __init__(self):
        """Initialize the agent manager."""
        self.agents: Dict[str, BaseAgent] = {}

    def register_agent(self, agent: BaseAgent):
        """Register an agent with the manager."""
        self.agents[agent.name] = agent
        logger.info(f"Agent '{agent.name}' registered with manager")

    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """Get an agent by name."""
        return self.agents.get(name)

    def initialize_all_agents(self) -> bool:
        """Initialize all registered agents."""
        success = True
        for name, agent in self.agents.items():
            if not agent.initialize():
                success = False
        return success

    async def execute_pipeline(self, pipeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Execute a pipeline of agents.

        Args:
            pipeline: List of dicts with keys:
                - 'agent': name of agent to execute
                - 'input': input data for agent
                - 'output_key': key to store result in overall output

        Returns:
            Dictionary of pipeline results
        """
        results = {}

        for step in pipeline:
            agent_name = step.get("agent")
            input_data = step.get("input", {})
            output_key = step.get("output_key", agent_name)

            # Get agent
            agent = self.get_agent(agent_name)
            if not agent:
                results[output_key] = {
                    "success": False,
                    "error": f"Agent '{agent_name}' not found",
                }
                continue

            # Process previous step outputs into input
            for key, value in input_data.items():
                if isinstance(value, str) and value.startswith("$result."):
                    result_key = value.split(".")[1]
                    if result_key in results:
                        input_data[key] = results[result_key]

            # Execute agent
            result = await agent.process(input_data)
            results[output_key] = {
                "success": result.success,
                "message": result.message,
                "data": result.data,
            }

            # Stop pipeline on failure if required
            if not result.success and step.get("stop_on_failure", False):
                break

        return results


# Create global agent manager
agent_manager = AgentManager()
