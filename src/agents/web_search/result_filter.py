"""Result filtering and ranking for web search."""

from typing import List, Dict, Any
from datetime import datetime, timedelta
import re

from src.utils.logging import get_logger

logger = get_logger(__name__)


# Trusted domains (higher priority)
TRUSTED_DOMAINS = [
    "gov", "edu", "org",
    "wikipedia.org", "reuters.com", "bbc.com", "nytimes.com",
    "techcrunch.com", "theverge.com", "arstechnica.com"
]

# Domains to avoid
BLOCKED_DOMAINS = [
    "example.com"  # Add spam/low-quality domains here
]


def filter_results(
    results: List[Dict[str, Any]],
    query: str,
    max_results: int = 5,
    require_recent: bool = False,
    recency_days: int = 30
) -> List[Dict[str, Any]]:
    """
    Filter and rank search results by quality.
    
    Args:
        results: Raw search results
        query: Original search query
        max_results: Maximum results to return
        require_recent: Whether to filter by recency
        recency_days: Maximum age in days for recent results
    
    Returns:
        Filtered and ranked results
    """
    logger.info(f"Filtering {len(results)} search results")
    
    # Step 1: Remove blocked domains
    filtered = [r for r in results if not _is_blocked_domain(r.get("url", ""))]
    
    # Step 2: Score each result
    scored_results = []
    for result in filtered:
        score = _calculate_result_score(result, query, require_recent, recency_days)
        result["quality_score"] = score
        scored_results.append(result)
    
    # Step 3: Sort by score
    scored_results.sort(key=lambda x: x["quality_score"], reverse=True)
    
    # Step 4: Take top N
    top_results = scored_results[:max_results]
    
    logger.info(f"Filtered down to {len(top_results)} results")
    
    return top_results


def _is_blocked_domain(url: str) -> bool:
    """Check if URL is from a blocked domain."""
    for domain in BLOCKED_DOMAINS:
        if domain in url.lower():
            return True
    return False


def _is_trusted_domain(url: str) -> bool:
    """Check if URL is from a trusted domain."""
    url_lower = url.lower()
    for domain in TRUSTED_DOMAINS:
        if domain in url_lower:
            return True
    return False


def _calculate_result_score(
    result: Dict[str, Any],
    query: str,
    require_recent: bool,
    recency_days: int
) -> float:
    """
    Calculate quality score for a search result.
    
    Args:
        result: Search result dict
        query: Search query
        require_recent: Whether recency matters
        recency_days: Days threshold for recency
    
    Returns:
        Quality score (0-1)
    """
    score = 0.0
    
    # Base score from search API (if available)
    api_score = result.get("score", 0.5)
    score += api_score * 0.4  # 40% weight
    
    # Domain authority
    url = result.get("url", "")
    if _is_trusted_domain(url):
        score += 0.3  # 30% bonus for trusted domains
    
    # Content length (not too short)
    content = result.get("content", "")
    if len(content) > 100:
        score += 0.1
    if len(content) > 300:
        score += 0.1
    
    # Keyword relevance
    title = result.get("title", "").lower()
    content_lower = content.lower()
    query_lower = query.lower()
    
    query_words = query_lower.split()
    title_matches = sum(1 for word in query_words if word in title)
    content_matches = sum(1 for word in query_words if word in content_lower)
    
    if query_words:
        relevance = (title_matches * 2 + content_matches) / (len(query_words) * 3)
        score += relevance * 0.2  # 20% weight
    
    # Recency (if required)
    if require_recent:
        published_date = result.get("published_date")
        if published_date:
            try:
                pub_date = datetime.fromisoformat(published_date.replace("Z", "+00:00"))
                age_days = (datetime.now() - pub_date).days
                
                if age_days <= recency_days:
                    # Bonus for recent content
                    recency_score = 1.0 - (age_days / recency_days)
                    score += recency_score * 0.2
            except Exception:
                pass  # Ignore date parsing errors
    
    # Normalize to 0-1
    return min(score, 1.0)


def deduplicate_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Remove duplicate results.
    
    Args:
        results: Search results
    
    Returns:
        Deduplicated results
    """
    seen_urls = set()
    unique_results = []
    
    for result in results:
        url = result.get("url", "")
        # Normalize URL (remove trailing slash, query params for dedup)
        normalized_url = re.sub(r'[?#].*$', '', url).rstrip('/')
        
        if normalized_url not in seen_urls:
            seen_urls.add(normalized_url)
            unique_results.append(result)
    
    return unique_results
