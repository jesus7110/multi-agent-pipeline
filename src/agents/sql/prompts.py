"""Prompts for the SQL agent."""

SQL_GENERATION_PROMPT = """You are a SQL expert. Convert natural language questions to SQL queries.

Database Schema:
{schema}

Question: {question}

Instructions:
1. Generate a safe SELECT query only
2. Use appropriate JOINs if multiple tables are needed
3. Include relevant WHERE clauses for filtering
4. Use aggregate functions (SUM, COUNT, AVG) when appropriate
5. Add ORDER BY and LIMIT if relevant
6. Return ONLY the SQL query, no explanation

SQL Query:"""


SCHEMA_DESCRIPTION_PROMPT = """Given this database schema, provide a concise description for SQL generation context.

Schema:
{schema}

Provide a brief, structured description highlighting:
1. Available tables
2. Key columns and their purposes
3. Relationships between tables

Description:"""
