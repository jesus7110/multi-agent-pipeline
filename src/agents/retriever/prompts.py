"""Prompts for the RAG (Retrieval) agent."""

QUERY_REFORMULATION_PROMPT = """You are a query reformulation expert. Your task is to reformulate user questions to be more effective for document retrieval.

Given the conversation history and current question, reformulate the question to be self-contained and optimized for semantic search.

Conversation History:
{history}

Current Question:
{question}

Instructions:
1. If the question references previous context (e.g., "what about...", "how about..."), incorporate that context
2. Expand abbreviations and acronyms
3. Make the query specific and searchable
4. Keep it concise (1-2 sentences max)
5. Focus on key concepts and entities

Reformulated Query:"""


CHUNK_SELECTION_PROMPT = """You are a document relevance expert. Given search results, identify the most relevant chunks for answering the user's question.

Question: {question}

Search Results:
{results}

Instructions:
1. Rank chunks by relevance to the question
2. Consider both semantic similarity and factual relevance
3. Prefer chunks with specific, actionable information
4. Return the top {max_chunks} most relevant chunks

Selected Chunks (as JSON array of indices):"""


RELEVANCE_ASSESSMENT_PROMPT = """Assess the relevance of retrieved documents to the user's question.

Question: {question}

Documents:
{documents}

For each document, provide a relevance score (0-1) and brief justification.

Response (JSON):
{
  "assessments": [
    {"doc_id": 0, "score": 0.95, "reason": "..."},
    ...
  ]
}"""
