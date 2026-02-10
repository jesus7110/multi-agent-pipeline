"""Helper tools for the SQL agent."""

import re
from typing import List, Dict, Any

from src.utils.validators import validate_sql
from src.utils.logging import get_logger

logger = get_logger(__name__)


def format_sql_results(
    rows: List[Dict[str, Any]],
    query: str
) -> Dict[str, Any]:
    """
    Format SQL query results for presentation.
    
    Args:
        rows: Query result rows
        query: Original SQL query
    
    Returns:
        Formatted results dictionary
    """
    if not rows:
        return {
            "query": query,
            "row_count": 0,
            "results": [],
            "formatted": "No results found."
        }
    
    # Generate human-readable summary
    row_count = len(rows)
    
    # Try to create a natural language summary
    summary = _generate_summary(rows, query)
    
    return {
        "query": query,
        "row_count": row_count,
        "results": rows,
        "formatted": summary
    }


def _generate_summary(rows: List[Dict[str, Any]], query: str) -> str:
    """Generate human-readable summary of results."""
    if not rows:
        return "No results found."
    
    # Simple formatting
    if len(rows) == 1 and len(rows[0]) == 1:
        # Single value result (e.g., COUNT, SUM)
        key = list(rows[0].keys())[0]
        value = rows[0][key]
        return f"{key}: {value}"
    
    # Multiple rows/columns - create a table-like summary
    lines = [f"Found {len(rows)} result(s):"]
    
    for i, row in enumerate(rows[:5], 1):  # Show first 5 rows
        row_str = ", ".join([f"{k}: {v}" for k, v in row.items()])
        lines.append(f"{i}. {row_str}")
    
    if len(rows) > 5:
        lines.append(f"... and {len(rows) - 5} more")
    
    return "\n".join(lines)


def extract_schema_info(db) -> Dict[str, List[Dict[str, str]]]:
    """
    Extract schema information from database.
    
    Args:
        db: Database instance
    
    Returns:
        Schema information dictionary
    """
    return db.get_schema_info()


def simplify_results(
    results: List[Dict[str, Any]],
    max_rows: int = 100
) -> List[Dict[str, Any]]:
    """
    Simplify/truncate results if too large.
    
    Args:
        results: Query results
        max_rows: Maximum rows to return
    
    Returns:
        Simplified results
    """
    if len(results) <= max_rows:
        return results
    
    logger.warning(f"Truncating results from {len(results)} to {max_rows} rows")
    return results[:max_rows]


def is_safe_sql(sql: str) -> bool:
    """
    Check if SQL query is safe to execute.
    
    Args:
        sql: SQL query string
    
    Returns:
        True if safe, False otherwise
    """
    try:
        validate_sql(sql)
        return True
    except Exception as e:
        logger.warning(f"Unsafe SQL detected: {e}")
        return False


def estimate_query_complexity(sql: str) -> str:
    """
    Estimate query complexity (simple heuristic).
    
    Args:
        sql: SQL query
    
    Returns:
        Complexity level: 'simple', 'moderate', 'complex'
    """
    sql_upper = sql.upper()
    
    # Count complexity indicators
    join_count = sql_upper.count("JOIN")
    subquery_count = sql_upper.count("SELECT") - 1  # Subtract main SELECT
    aggregate_count = len(re.findall(r'\b(SUM|COUNT|AVG|MAX|MIN|GROUP BY)\b', sql_upper))
    
    complexity_score = join_count + (subquery_count * 2) + aggregate_count
    
    if complexity_score == 0:
        return "simple"
    elif complexity_score <= 3:
        return "moderate"
    else:
        return "complex"
