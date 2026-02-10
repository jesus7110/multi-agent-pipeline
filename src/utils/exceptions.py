"""Custom exception classes for the multi-agent system."""


class MultiAgentError(Exception):
    """Base exception for all multi-agent system errors."""
    
    def __init__(self, message: str, error_code: str = None, context: dict = None):
        self.message = message
        self.error_code = error_code
        self.context = context or {}
        super().__init__(self.message)


class AgentError(MultiAgentError):
    """Base exception for agent-related errors."""
    pass


class AgentExecutionError(AgentError):
    """Raised when an agent fails to execute properly."""
    pass


class AgentTimeoutError(AgentError):
    """Raised when an agent execution times out."""
    pass


class AgentValidationError(AgentError):
    """Raised when agent input validation fails."""
    pass


class DatabaseError(MultiAgentError):
    """Raised when database operations fail."""
    pass


class VectorStoreError(MultiAgentError):
    """Raised when vector store operations fail."""
    pass


class LLMAPIError(MultiAgentError):
    """Raised when LLM API calls fail."""
    pass


class EmbeddingError(MultiAgentError):
    """Raised when embedding generation fails."""
    pass


class SearchAPIError(MultiAgentError):
    """Raised when search API calls fail."""
    pass


class ValidationError(MultiAgentError):
    """Raised when input validation fails."""
    pass


class ConfigurationError(MultiAgentError):
    """Raised when configuration is invalid or missing."""
    pass


class ProcessingError(MultiAgentError):
    """Raised when file processing operations fail."""
    pass

