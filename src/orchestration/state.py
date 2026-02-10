"""State schema for the multi-agent system using LangGraph."""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
import operator
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    """
    State schema that flows through the LangGraph workflow.
    
    Uses Annotated types with operator.add for fields that accumulate across nodes.
    """
    
    # Input fields
    question: str
    session_id: str
    
    # Conversation history (accumulates with operator.add)
    messages: Annotated[List[BaseMessage], operator.add]
    
    # Agent result fields (populated by respective agents)
    rag_results: Optional[List[Dict[str, Any]]]
    sql_results: Optional[Dict[str, Any]]
    web_results: Optional[List[Dict[str, Any]]]
    web_context: Optional[str]  # Formatted web search results for context
    reasoning_output: Optional[str]
    
    # Orchestration fields
    agents_needed: Optional[List[str]]
    execution_strategy: Optional[str]  # 'parallel' or 'sequential'
    agents_used: Annotated[List[str], operator.add]  # Accumulates agent names
    
    # Output field
    final_answer: str
    
    # Metadata
    timestamp: str
    turn_count: int
    error: Optional[str]
