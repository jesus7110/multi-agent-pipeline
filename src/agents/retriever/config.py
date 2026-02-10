"""Configuration for the RAG agent."""

from src.config.settings import get_settings

settings = get_settings()

# Number of documents to retrieve
TOP_K = settings.rag_top_k

# Minimum similarity score threshold (0-1)
SIMILARITY_THRESHOLD = settings.rag_similarity_threshold

# Maximum chunk size in tokens
MAX_CHUNK_SIZE = 1000

# Whether to use re-ranking
RERANK_ENABLED = False

# Maximum number of chunks to include in context
MAX_CHUNKS_IN_CONTEXT = 5

# Whether to reformulate queries based on conversation history
QUERY_REFORMULATION_ENABLED = True
