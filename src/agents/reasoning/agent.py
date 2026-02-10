"""Reasoning Agent implementation."""

from typing import Dict, Any

from src.agents.base import BaseAgent
from src.orchestration.state import AgentState
from src.agents.reasoning.prompts import REASONING_PROMPT, ANALYSIS_PROMPT


class ReasoningAgent(BaseAgent):
    """Pure LLM reasoning agent with no external tools."""
    
    def __init__(self, llm_client):
        """
        Initialize reasoning agent.
        
        Args:
            llm_client: LLM client for reasoning
        """
        super().__init__("reasoning", llm_client)
    
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Execute reasoning process.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with reasoning_output and agents_used
        """
        self.logger.info("Executing reasoning agent")
        
        # Extract question
        question = state.get('question', '')
        
        # Gather any available context from other agents
        context_parts = []
        
        if state.get('rag_results'):
            rag_context = state.get('rag_context', '')
            if rag_context:
                context_parts.append(f"Internal Documents:\n{rag_context}")
        
        if state.get('sql_results'):
            sql_formatted = state['sql_results'].get('formatted', '')
            if sql_formatted:
                context_parts.append(f"Database Query Results:\n{sql_formatted}")
        
        if state.get('web_results'):
            web_context = state.get('web_context', '')
            if web_context:
                context_parts.append(f"Web Search Results:\n{web_context}")
        
        # Build prompt
        if context_parts:
            # Analysis mode - we have data from other agents
            context_text = "\n\n".join(context_parts)
            prompt = ANALYSIS_PROMPT.format(
                question=question,
                data=context_text
            )
        else:
            # Pure reasoning mode - no external data
            prompt = REASONING_PROMPT.format(
                question=question,
                context="No additional context available. Use your knowledge and reasoning."
            )
        
        # Generate response
        response = self.llm_client.generate(
            prompt,
            system_prompt="You are a thoughtful reasoning assistant. Provide clear, well-structured answers."
        )
        
        self.logger.info("Reasoning complete")
        
        # Return results
        return {
            "reasoning_output": response,
            "agents_used": ["reasoning"]
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get reasoning agent capabilities."""
        return {
            "name": self.agent_name,
            "description": "Provides reasoning and analysis using LLM knowledge",
            "data_sources": ["LLM knowledge base", "Context from other agents"],
            "use_cases": [
                "Conceptual explanations",
                "Analysis and synthesis",
                "Comparisons",
                "General knowledge questions",
                "Reasoning about provided data"
            ]
        }
