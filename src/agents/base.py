"""Base agent interface for all specialized agents."""

from abc import ABC, abstractmethod
from typing import Dict, Any
import time

from src.orchestration.state import AgentState
from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import AgentError, AgentExecutionError, AgentValidationError

logger = get_logger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents."""
    
    def __init__(self, agent_name: str, llm_client=None, config: Dict[str, Any] = None):
        """
        Initialize base agent.
        
        Args:
            agent_name: Identifier for this agent
            llm_client: LLM client instance (optional, injected)
            config: Agent-specific configuration
        """
        self.agent_name = agent_name
        self.llm_client = llm_client
        self.config = config or {}
        self.settings = get_settings()
        self.logger = get_logger(f"{self.__class__.__name__}")
    
    @abstractmethod
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Main execution method - must be implemented by subclasses.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with state updates
        """
        pass
    
    def _validate_input(self, state: AgentState) -> bool:
        """
        Validate that state has required fields for this agent.
        
        Args:
            state: Agent state to validate
        
        Returns:
            True if valid
        
        Raises:
            AgentValidationError: If validation fails
        """
        if not isinstance(state, dict):
            raise AgentValidationError(f"{self.agent_name}: State must be a dictionary")
        
        if 'question' not in state or not state['question']:
            raise AgentValidationError(f"{self.agent_name}: State missing required field 'question'")
        
        return True
    
    def _handle_error(self, error: Exception) -> Dict[str, Any]:
        """
        Standardized error handling for agents.
        
        Args:
            error: Exception that occurred
        
        Returns:
            Dictionary with error information
        """
        error_msg = f"{self.agent_name} execution failed: {str(error)}"
        self.logger.error(error_msg)
        
        return {
            "error": error_msg,
            "agents_used": [f"{self.agent_name}_failed"]
        }
    
    def _log_execution(self, start_time: float, result: Dict[str, Any]) -> None:
        """
        Log execution metrics.
        
        Args:
            start_time: Execution start timestamp
            result: Execution result
        """
        execution_time = time.time() - start_time
        self.logger.info(
            f"{self.agent_name} completed in {execution_time:.2f}s"
        )
    
    def get_agent_name(self) -> str:
        """
        Get agent identifier.
        
        Returns:
            Agent name
        """
        return self.agent_name
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Get agent capabilities description.
        
        Returns:
            Dictionary describing what this agent can do
        """
        return {
            "name": self.agent_name,
            "description": self.__doc__ or "No description available"
        }
    
    def run(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Wrapper around execute with validation and error handling.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with state updates
        """
        start_time = time.time()
        
        try:
            # Validate input
            self._validate_input(state)
            
            # Execute agent logic
            result = self.execute(state, task_description)
            
            # Log execution
            self._log_execution(start_time, result)
            
            return result
        
        except Exception as e:
            return self._handle_error(e)
