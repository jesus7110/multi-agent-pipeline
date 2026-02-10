"""Input validation utilities."""

import re
from typing import Any, Dict
from src.utils.exceptions import ValidationError


def validate_query(query: str) -> bool:
    """
    Validate user query input.
    
    Args:
        query: User query string
    
    Returns:
        True if valid
    
    Raises:
        ValidationError: If query is invalid
    """
    if not query or not isinstance(query, str):
        raise ValidationError("Query must be a non-empty string")
    
    query = query.strip()
    
    if len(query) == 0:
        raise ValidationError("Query cannot be empty")
    
    if len(query) > 10000:
        raise ValidationError("Query exceeds maximum length of 10000 characters")
    
    return True


def validate_state(state: Dict[str, Any], required_fields: list) -> bool:
    """
    Validate that state has required fields.
    
    Args:
        state: State dictionary
        required_fields: List of required field names
    
    Returns:
        True if valid
    
    Raises:
        ValidationError: If required fields are missing
    """
    if not isinstance(state, dict):
        raise ValidationError("State must be a dictionary")
    
    missing_fields = [field for field in required_fields if field not in state]
    
    if missing_fields:
        raise ValidationError(
            f"State missing required fields: {', '.join(missing_fields)}"
        )
    
    return True


def validate_sql(sql: str) -> bool:
    """
    Validate SQL query for safety.
    
    Args:
        sql: SQL query string
    
    Returns:
        True if valid and safe
    
    Raises:
        ValidationError: If SQL is unsafe
    """
    if not sql or not isinstance(sql, str):
        raise ValidationError("SQL must be a non-empty string")
    
    sql_upper = sql.upper().strip()
    
    # Must start with SELECT
    if not sql_upper.startswith("SELECT"):
        raise ValidationError("Only SELECT queries are allowed")
    
    # Check for dangerous keywords
    dangerous_keywords = [
        "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE",
        "TRUNCATE", "EXEC", "EXECUTE", "GRANT", "REVOKE"
    ]
    
    for keyword in dangerous_keywords:
        if re.search(r'\b' + keyword + r'\b', sql_upper):
            raise ValidationError(f"Dangerous SQL keyword detected: {keyword}")
    
    # Check for multiple statements
    if ";" in sql[:-1]:  # Allow trailing semicolon
        raise ValidationError("Multiple SQL statements not allowed")
    
    return True


def sanitize_input(text: str) -> str:
    """
    Sanitize user input to remove potentially harmful content.
    
    Args:
        text: Input text
    
    Returns:
        Sanitized text
    """
    if not isinstance(text, str):
        return str(text)
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Normalize whitespace
    text = ' '.join(text.split())
    
    return text.strip()


def validate_session_id(session_id: str) -> bool:
    """
    Validate session ID format.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if valid
    
    Raises:
        ValidationError: If session ID is invalid
    """
    if not session_id or not isinstance(session_id, str):
        raise ValidationError("Session ID must be a non-empty string")
    
    # Allow alphanumeric, hyphens, and underscores
    if not re.match(r'^[a-zA-Z0-9_-]+$', session_id):
        raise ValidationError(
            "Session ID must contain only alphanumeric characters, hyphens, and underscores"
        )
    
    if len(session_id) > 100:
        raise ValidationError("Session ID exceeds maximum length of 100 characters")
    
    return True
