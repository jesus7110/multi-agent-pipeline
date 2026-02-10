"""Node functions for the LangGraph workflow."""

from typing import Dict, Any

from src.orchestration.state import AgentState
from src.agents.retriever.agent import RAGAgent
from src.agents.sql.agent import SQLAgent
from src.agents.web_search.agent import WebSearchAgent
from src.agents.reasoning.agent import ReasoningAgent
from src.agents.synthesizer.agent import SynthesizerAgent
from src.api.llm_clients import LLMClient
from src.utils.logging import get_logger

logger = get_logger(__name__)

# Initialize LLM client (shared across agents)
llm_client = LLMClient()


def rag_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute RAG agent.
    
    Args:
        state: Current state
    
    Returns:
        State updates from RAG agent
    """
    logger.info("Executing RAG node")
    agent = RAGAgent(llm_client=llm_client)
    return agent.run(state)


def sql_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute SQL agent.
    
    Args:
        state: Current state
    
    Returns:
        State updates from SQL agent
    """
    logger.info("Executing SQL node")
    agent = SQLAgent(llm_client=llm_client)
    return agent.run(state)


def web_search_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute Web Search agent.
    
    Args:
        state: Current state
    
    Returns:
        State updates from Web Search agent
    """
    logger.info("Executing Web Search node")
    agent = WebSearchAgent(llm_client=llm_client)
    return agent.run(state)


def reasoning_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute Reasoning agent.
    
    Args:
        state: Current state
    
    Returns:
        State updates from Reasoning agent
    """
    logger.info("Executing Reasoning node")
    agent = ReasoningAgent(llm_client=llm_client)
    return agent.run(state)


def synthesizer_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute Synthesizer agent.
    
    Args:
        state: Current state
    
    Returns:
        State updates from Synthesizer agent
    """
    logger.info("Executing Synthesizer node")
    agent = SynthesizerAgent(llm_client=llm_client)
    return agent.run(state)


def output_node(state: AgentState) -> Dict[str, Any]:
    """
    Format final output.
    
    Args:
        state: Current state
    
    Returns:
        State updates with formatted output
    """
    logger.info("Formatting output")
    
    # If we have a final_answer from synthesizer, use it
    if state.get('final_answer'):
        return {}  # No changes needed
    
    # Otherwise, format output from single agent
    agents_used = state.get('agents_used', [])
    
    if 'retrieval' in agents_used and state.get('rag_results'):
        # Format RAG results
        from src.agents.retriever.tools import format_documents_for_context
        docs = state['rag_results']
        answer = format_documents_for_context(docs)
        return {"final_answer": answer}
    
    elif 'sql' in agents_used and state.get('sql_results'):
        # Format SQL results
        sql_data = state['sql_results']
        answer = sql_data.get('formatted', 'No results')
        return {"final_answer": answer}
    
    
    elif 'web_search' in agents_used and state.get('web_results'):
        # Generate answer from web search results using LLM
        web_context = state.get('web_context', '')
        question = state.get('question', '')
        
        if web_context and web_context != "No web results found.":
            # Use LLM to synthesize answer from search results
            prompt = f"""Based on the following web search results, provide a comprehensive answer to the user's question.

Question: {question}

Web Search Results:
{web_context}

Instructions:
- Provide a clear, accurate answer based on the search results
- Include relevant details and facts
- If the information is time-sensitive, mention the timeframe
- Be concise but thorough
- Do not make up information not present in the search results

Answer:"""
            
            try:
                answer = llm_client.generate(prompt)
                return {"final_answer": answer}
            except Exception as e:
                logger.error(f"Failed to generate answer from web results: {e}")
                # Fallback to formatted results
                return {"final_answer": web_context}
        else:
            return {"final_answer": "I couldn't find relevant information from web search."}

    
    elif 'reasoning' in agents_used and state.get('reasoning_output'):
        # Use reasoning output
        return {"final_answer": state['reasoning_output']}
    
    else:
        # Fallback
        return {"final_answer": "I apologize, but I couldn't generate an answer to your question."}
