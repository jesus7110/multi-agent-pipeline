"""General helper functions for the multi-agent system."""

import json
import re
import time
import uuid
from functools import wraps
from typing import Any, Callable, List, Dict, Optional


def format_documents(docs: List[Dict[str, Any]], max_length: int = 500) -> str:
    """
    Format a list of documents for display.
    
    Args:
        docs: List of document dictionaries
        max_length: Maximum length for each document content
    
    Returns:
        Formatted string representation of documents
    """
    if not docs:
        return "No documents found."
    
    formatted = []
    for i, doc in enumerate(docs, 1):
        content = doc.get("content", "")
        if len(content) > max_length:
            content = content[:max_length] + "..."
        
        metadata = doc.get("metadata", {})
        source = metadata.get("source", "Unknown")
        
        formatted.append(f"[{i}] Source: {source}\n{content}")
    
    return "\n\n".join(formatted)


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
    
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def extract_json(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON from text that may contain other content.
    
    Args:
        text: Text potentially containing JSON
    
    Returns:
        Parsed JSON dict or None if not found
    """
    # Try to find JSON in code blocks
    json_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
    match = re.search(json_pattern, text, re.DOTALL)
    
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    
    # Try to find raw JSON
    try:
        # Find first { and last }
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
    except json.JSONDecodeError:
        pass
    
    return None


def generate_session_id() -> str:
    """
    Generate a unique session ID.
    
    Returns:
        UUID-based session ID
    """
    return f"session_{uuid.uuid4().hex[:16]}"


def measure_time(func: Callable) -> Callable:
    """
    Decorator to measure function execution time.
    
    Args:
        func: Function to measure
    
    Returns:
        Wrapped function that logs execution time
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        print(f"{func.__name__} executed in {execution_time:.2f}s")
        
        return result
    
    return wrapper


def safe_get(data: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    """
    Safely get nested dictionary values.
    
    Args:
        data: Dictionary to query
        *keys: Sequence of keys to traverse
        default: Default value if key not found
    
    Returns:
        Value at the nested key or default
    """
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key)
            if current is None:
                return default
        else:
            return default
    return current


def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """
    Split a list into chunks of specified size.
    
    Args:
        lst: List to chunk
        chunk_size: Size of each chunk
    
    Returns:
        List of chunks
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def sanitize_sql(sql: str) -> str:
    """
    Basic SQL sanitization (remove comments, normalize whitespace).
    
    Args:
        sql: SQL query string
    
    Returns:
        Sanitized SQL
    """
    # Remove SQL comments
    sql = re.sub(r'--.*$', '', sql, flags=re.MULTILINE)
    sql = re.sub(r'/\*.*?\*/', '', sql, flags=re.DOTALL)
    
    # Normalize whitespace
    sql = ' '.join(sql.split())
    
    return sql.strip()
