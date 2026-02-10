"""Supervisor node for intelligent query routing."""

from typing import Dict, Any
from pydantic import BaseModel

from src.orchestration.state import AgentState
from src.api.llm_clients import LLMClient
from src.utils.logging import get_logger

logger = get_logger(__name__)


# Pydantic model for structured supervisor output
class SupervisorDecision(BaseModel):
    """Structured output from supervisor."""
    agents_needed: list[str]
    execution_strategy: str  # 'parallel' or 'sequential'
    reasoning: str


SUPERVISOR_ROUTING_PROMPT = """You are an intelligent query router for a multi-agent system. Analyze the user's question and determine which agents should handle it.

Available Agents:
1. **retrieval**: Searches internal documents and knowledge base
   - Use for: company policies, procedures, internal documentation
   
2. **sql**: Queries structured database
   - Use for: sales data, metrics, analytics, numerical queries
   
3. **web_search**: Searches the internet
   - Use for: current events, external information, industry trends, competitors
   
4. **reasoning**: Pure LLM reasoning and analysis
   - Use for: conceptual questions, explanations, analysis of provided data

User Question:
{question}

Conversation History:
{history}

Instructions:
1. Determine which agents are needed (can be multiple)
2. Choose execution strategy:
   - "parallel": agents can run simultaneously (no dependencies)
   - "sequential": agents must run in order (has dependencies)
3. Provide clear reasoning for your decision

Respond with JSON matching this structure:
{{
  "agents_needed": ["agent1", "agent2"],
  "execution_strategy": "parallel",
  "reasoning": "explanation of why these agents were chosen"
}}"""


class SupervisorNode:
    """Supervisor for routing queries to appropriate agents."""
    
    def __init__(self, llm_client: LLMClient = None):
        """
        Initialize supervisor.
        
        Args:
            llm_client: LLM client for decision making
        """
        self.llm_client = llm_client or LLMClient()
        self.logger = get_logger(__name__)
    
    def analyze_query(self, state: AgentState) -> Dict[str, Any]:
        """
        Analyze query and determine routing.
        
        Args:
            state: Current agent state
        
        Returns:
            Dictionary with agents_needed and execution_strategy
        """
        self.logger.info("Supervisor analyzing query")
        
        question = state.get('question', '')
        messages = state.get('messages', [])
        
        # Build conversation history
        history_text = ""
        if messages:
            for msg in messages[-4:]:  # Last 4 messages
                history_text += f"{msg.type}: {msg.content}\n"
        
        # Build prompt
        prompt = SUPERVISOR_ROUTING_PROMPT.format(
            question=question,
            history=history_text or "No previous conversation"
        )
        
        # Get structured decision from LLM
        try:
            decision_dict = self.llm_client.generate_structured(
                prompt,
                schema=SupervisorDecision,
                system_prompt="You are an expert query router. Analyze carefully and choose the right agents."
            )
            
            decision = SupervisorDecision(**decision_dict)
            
            self.logger.info(
                f"Supervisor decision: {decision.agents_needed} ({decision.execution_strategy})"
            )
            self.logger.info(f"Reasoning: {decision.reasoning}")
            
            return {
                "agents_needed": decision.agents_needed,
                "execution_strategy": decision.execution_strategy,
                "supervisor_reasoning": decision.reasoning
            }
        
        except Exception as e:
            self.logger.error(f"Supervisor decision failed: {e}")
            # Fallback to reasoning agent
            return {
                "agents_needed": ["reasoning"],
                "execution_strategy": "single",
                "supervisor_reasoning": "Fallback to reasoning agent due to routing error"
            }


def supervisor_node(state: AgentState) -> Dict[str, Any]:
    """
    Supervisor node function for LangGraph.
    
    Args:
        state: Current state
    
    Returns:
        State updates
    """
    supervisor = SupervisorNode()
    return supervisor.analyze_query(state)
