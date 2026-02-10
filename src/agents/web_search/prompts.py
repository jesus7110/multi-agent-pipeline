"""Prompts for the Web Search agent."""

QUERY_OPTIMIZATION_PROMPT = """You are a search query optimization expert. Transform conversational questions into effective search engine queries.

Conversation History:
{history}

Current Question:
{question}

Instructions:
1. Remove conversational filler words
2. Add temporal context if relevant (e.g., "2025", "latest", "recent")
3. Expand abbreviations
4. Make the query specific and searchable
5. If it's a follow-up question, incorporate previous context
6. Keep it concise (5-10 words max)

Optimized Search Query:"""


RELEVANCE_SCORING_PROMPT = """Score the relevance of this search result to the user's question.

Question: {question}

Search Result:
Title: {title}
Content: {content}

Provide a relevance score from 0-1 and brief justification.

Response (JSON):
{
  "score": 0.85,
  "reason": "..."
}"""


INFORMATION_EXTRACTION_PROMPT = """Extract key information from these search results that answers the user's question.

Question: {question}

Search Results:
{results}

Instructions:
1. Extract only information relevant to the question
2. Preserve factual accuracy
3. Note the source for each fact
4. Summarize concisely

Extracted Information:"""
