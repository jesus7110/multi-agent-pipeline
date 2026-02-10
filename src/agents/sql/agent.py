"""SQL Agent implementation."""

from typing import Dict, Any

from src.agents.base import BaseAgent
from src.orchestration.state import AgentState
from src.storage.database import Database
from src.agents.sql.query_generator import QueryGenerator
from src.agents.sql.tools import (
    format_sql_results,
    extract_schema_info,
    simplify_results,
    is_safe_sql,
    estimate_query_complexity
)
from src.utils.exceptions import AgentExecutionError


class SQLAgent(BaseAgent):
    """Agent that converts natural language to SQL and executes queries."""
    
    def __init__(self, llm_client):
        """
        Initialize SQL agent.
        
        Args:
            llm_client: LLM client for SQL generation
        """
        super().__init__("sql", llm_client)
        self.database = Database()
        self.query_generator = QueryGenerator(llm_client)
    
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Execute SQL agent process.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with sql_results and agents_used
        """
        self.logger.info("Executing SQL agent")
        
        # Extract question
        question = state.get('question', '')
        
        # Step 1: Get database schema
        schema_info = extract_schema_info(self.database)
        self.logger.info(f"Retrieved schema for {len(schema_info)} tables")
        
        # Step 2: Generate SQL query
        sql_query = self.query_generator.generate_query(question, schema_info)
        
        # Step 3: Validate SQL safety
        if not is_safe_sql(sql_query):
            raise AgentExecutionError("Generated SQL query failed safety validation")
        
        # Log complexity
        complexity = estimate_query_complexity(sql_query)
        self.logger.info(f"Query complexity: {complexity}")
        
        # Step 4: Execute query
        try:
            results = self.database.execute_query(
                sql_query,
                timeout=self.settings.sql_query_timeout,
                max_rows=self.settings.sql_max_rows
            )
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            raise AgentExecutionError(f"SQL execution failed: {str(e)}")
        
        self.logger.info(f"Query returned {len(results)} rows")
        
        # Step 5: Simplify results if needed
        results = simplify_results(results)
        
        # Step 6: Format results
        formatted_results = format_sql_results(results, sql_query)
        
        # Return results
        return {
            "sql_results": formatted_results,
            "agents_used": ["sql"]
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get SQL agent capabilities."""
        return {
            "name": self.agent_name,
            "description": "Queries structured data from PostgreSQL database",
            "data_sources": ["PostgreSQL database"],
            "use_cases": [
                "Sales data and metrics",
                "User analytics",
                "Financial reports",
                "Operational statistics"
            ]
        }
