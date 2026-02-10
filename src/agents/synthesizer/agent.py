"""Synthesizer Agent implementation."""

from typing import Dict, Any

from src.agents.base import BaseAgent
from src.orchestration.state import AgentState
from src.agents.synthesizer.prompts import SYNTHESIS_PROMPT
from src.agents.synthesizer.citation_manager import add_citations


class SynthesizerAgent(BaseAgent):
    """Agent that synthesizes results from multiple agents into a coherent answer."""
    
    def __init__(self, llm_client):
        """
        Initialize synthesizer agent.
        
        Args:
            llm_client: LLM client for synthesis
        """
        super().__init__("synthesizer", llm_client)
    
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Execute synthesis process.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with final_answer and agents_used
        """
        self.logger.info("Executing synthesizer agent")
        
        # Extract question
        question = state.get('question', '')
        
        # Gather all agent results
        source_sections = []
        sources_dict = {}
        
        # RAG results
        if state.get('rag_results'):
            rag_context = state.get('rag_context', '')
            if rag_context:
                source_sections.append(
                    f"Internal Documents:\n{rag_context}"
                )
                sources_dict['rag_results'] = state['rag_results']
        
        # SQL results
        if state.get('sql_results'):
            sql_formatted = state['sql_results'].get('formatted', '')
            if sql_formatted:
                source_sections.append(
                    f"Database Query Results:\n{sql_formatted}"
                )
                sources_dict['sql_results'] = state['sql_results']
        
        # Web results
        if state.get('web_results'):
            web_context = state.get('web_context', '')
            if web_context:
                source_sections.append(
                    f"Web Search Results:\n{web_context}"
                )
                sources_dict['web_results'] = state['web_results']
        
        # Reasoning output
        if state.get('reasoning_output'):
            reasoning = state['reasoning_output']
            source_sections.append(
                f"Analysis:\n{reasoning}"
            )
        
        # Build synthesis prompt
        sources_text = "\n\n---\n\n".join(source_sections)
        
        prompt = SYNTHESIS_PROMPT.format(
            question=question,
            sources=sources_text
        )
        
        # Generate synthesized answer
        synthesized_answer = self.llm_client.generate(
            prompt,
            system_prompt="You are an expert at synthesizing information from multiple sources. Provide clear, well-cited answers."
        )
        
        self.logger.info("Synthesis complete")
        
        # Add citations
        result = add_citations(synthesized_answer, sources_dict)
        
        # Combine answer with citations
        final_answer = result['answer'] + result['citation_text']
        
        # Return results
        return {
            "final_answer": final_answer,
            "citations": result['citations'],
            "agents_used": ["synthesizer"]
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get synthesizer agent capabilities."""
        return {
            "name": self.agent_name,
            "description": "Combines information from multiple agents into coherent answers",
            "data_sources": ["All other agents"],
            "use_cases": [
                "Multi-source queries",
                "Comprehensive analysis",
                "Comparative questions",
                "Complex information synthesis"
            ]
        }
