"""Web Search Agent implementation."""

from typing import Dict, Any

from src.agents.base import BaseAgent
from src.orchestration.state import AgentState
from src.agents.web_search.search_apis import SearchAPIClient
from src.agents.web_search.query_optimizer import optimize_search_query
from src.agents.web_search.result_filter import filter_results, deduplicate_results
from src.config.settings import get_settings


class WebSearchAgent(BaseAgent):
    """Agent that searches the web for external information."""
    
    def __init__(self, llm_client=None):
        """
        Initialize web search agent.
        
        Args:
            llm_client: LLM client for query optimization
        """
        super().__init__("web_search", llm_client)
        self.search_client = SearchAPIClient(provider="tavily")
        self.settings = get_settings()
    
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Execute web search process.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with web_results and agents_used
        """
        self.logger.info("Executing web search agent")
        
        # Extract query from state
        question = state.get('question', '')
        messages = state.get('messages', [])
        
        # Step 1: Optimize search query
        search_query = optimize_search_query(
            question,
            conversation_history=messages,
            llm_client=self.llm_client
        )
        
        self.logger.info(f"Search query: {search_query}")
        
        # Step 2: Execute search
        search_results = self.search_client.search(
            query=search_query,
            num_results=self.settings.web_search_max_results * 2,  # Get more, then filter
            search_depth="basic"
        )
        
        self.logger.info(f"Search returned {len(search_results)} results")
        
        # Step 3: Deduplicate
        search_results = deduplicate_results(search_results)
        
        # Step 4: Filter and rank results
        # Determine if recency matters (keywords like "latest", "current", "recent")
        require_recent = any(
            word in question.lower()
            for word in ["latest", "current", "recent", "new", "today", "now"]
        )
        
        filtered_results = filter_results(
            search_results,
            query=search_query,
            max_results=self.settings.web_search_max_results,
            require_recent=require_recent,
            recency_days=30
        )
        
        # Step 5: Format results
        formatted_results = self._format_results(filtered_results)
        
        # Return results
        return {
            "web_results": filtered_results,
            "web_context": formatted_results,
            "agents_used": ["web_search"]
        }
    
    def _format_results(self, results: list) -> str:
        """Format search results for context."""
        if not results:
            return "No web results found."
        
        formatted = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            url = result.get("url", "")
            content = result.get("content", "")
            
            # Truncate content if too long
            if len(content) > 500:
                content = content[:500] + "..."
            
            formatted.append(
                f"[{i}] {title}\n"
                f"URL: {url}\n"
                f"{content}\n"
            )
        
        return "\n---\n".join(formatted)
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get web search agent capabilities."""
        return {
            "name": self.agent_name,
            "description": "Searches the web for current information and external data",
            "data_sources": ["Web search (Tavily API)"],
            "use_cases": [
                "Current events and news",
                "Industry trends and benchmarks",
                "External company information",
                "Technical documentation",
                "Market research"
            ]
        }
