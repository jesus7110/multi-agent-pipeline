"""Search API wrapper for Tavily and other providers."""

from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential

try:
    from tavily import TavilyClient
except ImportError:
    TavilyClient = None

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import SearchAPIError

logger = get_logger(__name__)


class SearchAPIClient:
    """Wrapper for different search API providers."""
    
    def __init__(self, provider: str = "tavily"):
        """
        Initialize search API client.
        
        Args:
            provider: Search provider ('tavily' or 'brave')
        """
        self.settings = get_settings()
        self.provider = provider.lower()
        
        if self.provider == "tavily":
            if TavilyClient is None:
                raise SearchAPIError("Tavily package not installed")
            self.client = TavilyClient(api_key=self.settings.tavily_api_key)
        else:
            raise SearchAPIError(f"Unsupported search provider: {provider}")
        
        logger.info(f"Initialized search client: {self.provider}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def search(
        self,
        query: str,
        num_results: int = 5,
        search_depth: str = "basic",
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute search query.
        
        Args:
            query: Search query string
            num_results: Number of results to return
            search_depth: Search depth ('basic' or 'advanced')
            include_domains: Optional list of domains to include
            exclude_domains: Optional list of domains to exclude
        
        Returns:
            List of search results
        """
        try:
            if self.provider == "tavily":
                return self._search_tavily(
                    query,
                    num_results,
                    search_depth,
                    include_domains,
                    exclude_domains
                )
            else:
                raise SearchAPIError(f"Search not implemented for {self.provider}")
        
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise SearchAPIError(f"Search API error: {str(e)}")
    
    def _search_tavily(
        self,
        query: str,
        num_results: int,
        search_depth: str,
        include_domains: Optional[List[str]],
        exclude_domains: Optional[List[str]]
    ) -> List[Dict[str, Any]]:
        """Execute search using Tavily API."""
        search_params = {
            "query": query,
            "max_results": num_results,
            "search_depth": search_depth,
            "include_answer": False,
            "include_raw_content": False
        }
        
        if include_domains:
            search_params["include_domains"] = include_domains
        
        if exclude_domains:
            search_params["exclude_domains"] = exclude_domains
        
        response = self.client.search(**search_params)
        
        # Normalize response format
        results = []
        for item in response.get("results", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
                "score": item.get("score", 0.0),
                "published_date": item.get("published_date")
            })
        
        logger.info(f"Tavily search returned {len(results)} results")
        return results
