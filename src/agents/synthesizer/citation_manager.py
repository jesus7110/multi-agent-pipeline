"""Citation management for the synthesizer agent."""

from typing import Dict, Any, List
import re


def add_citations(answer: str, sources: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add citations to synthesized answer.
    
    Args:
        answer: Synthesized answer text
        sources: Dictionary of source data
    
    Returns:
        Dictionary with answer and formatted citations
    """
    citations = []
    citation_num = 1
    
    # Build citation list from sources
    if sources.get('rag_results'):
        for doc in sources['rag_results']:
            metadata = doc.get('metadata', {})
            source_name = metadata.get('source', 'Internal Document')
            citations.append({
                'number': citation_num,
                'type': 'internal',
                'source': source_name,
                'description': f"Internal Document: {source_name}"
            })
            citation_num += 1
    
    if sources.get('sql_results'):
        sql_data = sources['sql_results']
        citations.append({
            'number': citation_num,
            'type': 'database',
            'source': 'Internal Database',
            'description': 'Internal Database Query',
            'query': sql_data.get('query', '')
        })
        citation_num += 1
    
    if sources.get('web_results'):
        for result in sources['web_results']:
            citations.append({
                'number': citation_num,
                'type': 'web',
                'source': result.get('title', 'Web Source'),
                'url': result.get('url', ''),
                'description': result.get('title', 'Web Source')
            })
            citation_num += 1
    
    # Format citations
    citation_text = format_citations(citations)
    
    return {
        'answer': answer,
        'citations': citations,
        'citation_text': citation_text
    }


def format_citations(citations: List[Dict[str, Any]]) -> str:
    """
    Format citations for display.
    
    Args:
        citations: List of citation dictionaries
    
    Returns:
        Formatted citation text
    """
    if not citations:
        return ""
    
    lines = ["\n\nSources:"]
    
    for cite in citations:
        num = cite['number']
        cite_type = cite['type']
        
        if cite_type == 'internal':
            lines.append(f"[{num}] {cite['description']}")
        
        elif cite_type == 'database':
            lines.append(f"[{num}] {cite['description']}")
        
        elif cite_type == 'web':
            url = cite.get('url', '')
            lines.append(f"[{num}] {cite['description']}")
            if url:
                lines.append(f"    {url}")
    
    return "\n".join(lines)


def extract_citation_markers(text: str) -> List[int]:
    """
    Extract citation markers [1], [2], etc. from text.
    
    Args:
        text: Text with citation markers
    
    Returns:
        List of citation numbers found
    """
    markers = re.findall(r'\[(\d+)\]', text)
    return [int(m) for m in markers]


def validate_citations(answer: str, num_sources: int) -> bool:
    """
    Validate that citations in answer are valid.
    
    Args:
        answer: Answer text with citations
        num_sources: Number of available sources
    
    Returns:
        True if all citations are valid
    """
    markers = extract_citation_markers(answer)
    
    for marker in markers:
        if marker < 1 or marker > num_sources:
            return False
    
    return True
