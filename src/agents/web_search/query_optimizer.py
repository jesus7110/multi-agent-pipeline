"""Query optimization for web search."""

from typing import List
from langchain_core.messages import BaseMessage, HumanMessage

from src.agents.web_search.prompts import QUERY_OPTIMIZATION_PROMPT
from src.utils.logging import get_logger

logger = get_logger(__name__)


def optimize_search_query(
    question: str,
    conversation_history: List[BaseMessage] = None,
    llm_client=None
) -> str:
    """
    Optimize user query for search engines.
    
    Args:
        question: Original user question
        conversation_history: Previous messages for context
        llm_client: LLM client for optimization
    
    Returns:
        Optimized search query
    """
    # If no LLM client, do basic optimization
    if not llm_client:
        return _basic_optimization(question)
    
    # Build history context
    history_text = ""
    if conversation_history:
        for msg in conversation_history[-3:]:  # Last 3 messages
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            history_text += f"{role}: {msg.content}\n"
    
    # Use LLM for optimization
    prompt = QUERY_OPTIMIZATION_PROMPT.format(
        history=history_text or "No previous context",
        question=question
    )
    
    try:
        optimized = llm_client.generate(prompt)
        optimized = optimized.strip()
        
        logger.info(f"Optimized query: '{question}' -> '{optimized}'")
        return optimized
    
    except Exception as e:
        logger.warning(f"Query optimization failed: {e}, using basic optimization")
        return _basic_optimization(question)


def _basic_optimization(question: str) -> str:
    """
    Basic query optimization without LLM.
    
    Args:
        question: Original question
    
    Returns:
        Optimized query
    """
    # Remove question words
    query = question.lower()
    
    question_words = [
        "what", "when", "where", "who", "why", "how",
        "is", "are", "was", "were", "do", "does", "did",
        "can", "could", "would", "should", "the", "a", "an"
    ]
    
    words = query.split()
    filtered_words = [w for w in words if w not in question_words]
    
    # Rejoin
    optimized = " ".join(filtered_words)
    
    # Add year if asking about current/latest
    if any(word in query for word in ["latest", "current", "recent", "new"]):
        optimized += " 2025"
    
    return optimized or question  # Fallback to original if empty
