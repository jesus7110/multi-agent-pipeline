"""PostgreSQL database interface for SQL agent queries."""

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import DatabaseError

logger = get_logger(__name__)


class Database:
    """PostgreSQL database connection manager."""
    
    def __init__(self, max_connections: int = 10):
        """
        Initialize database connection pool.
        
        Args:
            max_connections: Maximum number of connections in pool
        """
        self.settings = get_settings()
        self.connection_pool = None
        self.max_connections = max_connections
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize connection pool."""
        try:
            self.connection_pool = psycopg2.pool.SimpleConnectionPool(
                1,  # Min connections
                self.max_connections,  # Max connections
                self.settings.database_url
            )
            logger.info("Database connection pool initialized")
        except Exception as e:
            logger.error(f"Failed to initialize database pool: {e}")
            raise DatabaseError(f"Database initialization failed: {str(e)}")
    
    @contextmanager
    def get_connection(self):
        """
        Get a connection from the pool (context manager).
        
        Yields:
            Database connection
        """
        conn = None
        try:
            conn = self.connection_pool.getconn()
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database connection error: {e}")
            raise DatabaseError(f"Database operation failed: {str(e)}")
        finally:
            if conn:
                self.connection_pool.putconn(conn)
    
    def execute_query(
        self,
        sql: str,
        params: Optional[tuple] = None,
        timeout: int = 30,
        max_rows: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query and return results.
        
        Args:
            sql: SQL query string
            params: Optional query parameters
            timeout: Query timeout in seconds
            max_rows: Maximum number of rows to return
        
        Returns:
            List of result rows as dictionaries
        """
        with self.get_connection() as conn:
            try:
                # Set statement timeout
                with conn.cursor() as cur:
                    cur.execute(f"SET statement_timeout = {timeout * 1000}")
                
                # Execute query
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(sql, params)
                    
                    # Fetch limited results
                    results = cur.fetchmany(max_rows)
                    
                    # Convert to list of dicts
                    return [dict(row) for row in results]
            
            except psycopg2.Error as e:
                logger.error(f"Query execution failed: {e}")
                raise DatabaseError(f"Query failed: {str(e)}")
    
    def get_schema_info(self) -> Dict[str, List[Dict[str, str]]]:
        """
        Retrieve database schema information for SQL generation context.
        
        Returns:
            Dictionary mapping table names to column information
        """
        schema_query = """
        SELECT 
            table_name,
            column_name,
            data_type,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
        """
        
        try:
            results = self.execute_query(schema_query)
            
            # Group by table
            schema = {}
            for row in results:
                table = row['table_name']
                if table not in schema:
                    schema[table] = []
                
                schema[table].append({
                    'column': row['column_name'],
                    'type': row['data_type'],
                    'nullable': row['is_nullable'] == 'YES'
                })
            
            logger.info(f"Retrieved schema for {len(schema)} tables")
            return schema
        
        except Exception as e:
            logger.error(f"Failed to retrieve schema: {e}")
            raise DatabaseError(f"Schema retrieval failed: {str(e)}")
    
    def validate_connection(self) -> bool:
        """
        Validate database connection.
        
        Returns:
            True if connection is valid
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    result = cur.fetchone()
                    return result[0] == 1
        except Exception as e:
            logger.error(f"Connection validation failed: {e}")
            return False
    
    def close(self):
        """Close all connections in the pool."""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("Database connection pool closed")
