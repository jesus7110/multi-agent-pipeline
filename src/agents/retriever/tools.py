"""Helper tools for the RAG agent."""

from typing import List, Dict, Any
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage


def generate_search_query(
    question: str,
    conversation_history: List[BaseMessage],
    llm_client=None
) -> str:
    """
    Reformulate query considering conversation context.
    
    Args:
        question: Current user question
        conversation_history: Previous messages
        llm_client: LLM client for reformulation
    
    Returns:
        Reformulated query string
    """
    # If no history or no LLM client, return original question
    if not conversation_history or not llm_client:
        return question
    
    # Build history context
    history_text = ""
    for msg in conversation_history[-4:]:  # Last 4 messages
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        history_text += f"{role}: {msg.content}\n"
    
    from src.agents.retriever.prompts import QUERY_REFORMULATION_PROMPT
    
    prompt = QUERY_REFORMULATION_PROMPT.format(
        history=history_text,
        question=question
    )
    
    try:
        reformulated = llm_client.generate(prompt)
        return reformulated.strip()
    except Exception:
        # Fallback to original question
        return question


def rerank_results(results: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    """
    Re-rank results (placeholder for future implementation).
    
    Args:
        results: Search results
        query: Search query
    
    Returns:
        Re-ranked results
    """
    # For now, just return results as-is
    # Future: implement cross-encoder re-ranking
    return results


def extract_relevant_chunks(
    documents: List[Dict[str, Any]],
    max_chunks: int = 5
) -> List[Dict[str, Any]]:
    """
    Select most relevant chunks from documents.
    
    Args:
        documents: List of document dicts
        max_chunks: Maximum number of chunks to return
    
    Returns:
        Selected chunks
    """
    # Sort by similarity score (descending)
    sorted_docs = sorted(
        documents,
        key=lambda x: x.get('similarity_score', 0),
        reverse=True
    )
    
    return sorted_docs[:max_chunks]


def calculate_confidence(search_results: List[Dict[str, Any]]) -> float:
    """
    Calculate confidence score based on search results.
    
    Args:
        search_results: List of search results with similarity scores
    
    Returns:
        Confidence score (0-1)
    """
    if not search_results:
        return 0.0
    
    # Average of top 3 similarity scores
    top_scores = [
        r.get('similarity_score', 0)
        for r in search_results[:3]
    ]
    
    if not top_scores:
        return 0.0
    
    return sum(top_scores) / len(top_scores)


def deduplicate_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Remove duplicate documents from results.
    
    Args:
        results: Search results
    
    Returns:
        Deduplicated results
    """
    seen_content = set()
    unique_results = []
    
    for result in results:
        content = result.get('content', '')
        # Use first 100 chars as fingerprint
        fingerprint = content[:100]
        
        if fingerprint not in seen_content:
            seen_content.add(fingerprint)
            unique_results.append(result)
    
    return unique_results


def format_documents_for_context(documents: List[Dict[str, Any]]) -> str:
    """
    Format documents for inclusion in LLM context.
    
    Args:
        documents: List of document dicts
    
    Returns:
        Formatted string
    """
    if not documents:
        return "No relevant documents found."
    
    formatted = []
    for i, doc in enumerate(documents, 1):
        content = doc.get('content', '')
        metadata = doc.get('metadata', {})
        source = metadata.get('source', 'Unknown')
        score = doc.get('similarity_score', 0)
        
        formatted.append(
            f"[Document {i}] (Relevance: {score:.2f})\n"
            f"Source: {source}\n"
            f"{content}\n"
        )
    
    return "\n---\n".join(formatted)
