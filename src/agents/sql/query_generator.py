"""SQL query generation logic."""

from typing import Dict, Any, List

from src.api.llm_clients import LLMClient
from src.agents.sql.prompts import SQL_GENERATION_PROMPT
from src.utils.logging import get_logger

logger = get_logger(__name__)


class QueryGenerator:
    """Handles SQL query generation from natural language."""
    
    def __init__(self, llm_client: LLMClient):
        """
        Initialize query generator.
        
        Args:
            llm_client: LLM client for query generation
        """
        self.llm_client = llm_client
    
    def generate_query(
        self,
        question: str,
        schema_info: Dict[str, List[Dict[str, Any]]]
    ) -> str:
        """
        Generate SQL query from natural language question.
        
        Args:
            question: Natural language question
            schema_info: Database schema information
        
        Returns:
            Generated SQL query string
        """
        # Format schema for prompt
        schema_text = self._format_schema(schema_info)
        
        # Build prompt
        prompt = SQL_GENERATION_PROMPT.format(
            schema=schema_text,
            question=question
        )
        
        # Generate SQL
        sql_query = self.llm_client.generate(
            prompt,
            system_prompt="You are a SQL expert. Generate only valid SELECT queries."
        )
        
        # Clean up the response
        sql_query = self._extract_sql(sql_query)
        
        logger.info(f"Generated SQL: {sql_query}")
        
        return sql_query
    
    def _format_schema(self, schema_info: Dict[str, List[Dict[str, Any]]]) -> str:
        """
        Format schema information for the prompt.
        
        Args:
            schema_info: Schema dictionary
        
        Returns:
            Formatted schema string
        """
        schema_lines = []
        
        for table_name, columns in schema_info.items():
            col_defs = []
            for col in columns:
                nullable = "NULL" if col['nullable'] else "NOT NULL"
                col_defs.append(f"  {col['column']} {col['type']} {nullable}")
            
            schema_lines.append(f"{table_name}:")
            schema_lines.extend(col_defs)
            schema_lines.append("")  # Blank line between tables
        
        return "\n".join(schema_lines)
    
    def _extract_sql(self, response: str) -> str:
        """
        Extract SQL query from LLM response.
        
        Args:
            response: LLM response text
        
        Returns:
            Extracted SQL query
        """
        # Remove markdown code blocks if present
        if "```sql" in response:
            start = response.find("```sql") + 6
            end = response.find("```", start)
            response = response[start:end]
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            response = response[start:end]
        
        # Clean up
        sql = response.strip()
        
        # Remove any trailing semicolon for consistency
        if sql.endswith(";"):
            sql = sql[:-1]
        
        return sql
