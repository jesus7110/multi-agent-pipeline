"""RAG (Retrieval-Augmented Generation) Agent implementation."""

from typing import Dict, Any, List

from src.agents.base import BaseAgent
from src.orchestration.state import AgentState
from src.storage.vector_store import VectorStore
from src.api.embedding_clients import EmbeddingClient
from src.agents.retriever import config
from src.agents.retriever.tools import (
    generate_search_query,
    extract_relevant_chunks,
    calculate_confidence,
    deduplicate_results,
    format_documents_for_context
)
from src.utils.exceptions import VectorStoreError


class RAGAgent(BaseAgent):
    """Agent that retrieves relevant documents from vector database."""
    
    def __init__(self, llm_client=None):
        """
        Initialize RAG agent.
        
        Args:
            llm_client: LLM client for query reformulation
        """
        super().__init__("retrieval", llm_client)
        
        # Try to initialize vector store, but don't fail if pgvector is unavailable
        try:
            self.vector_store = VectorStore()
            self.embedding_client = EmbeddingClient()
            self.vector_store_available = True
        except VectorStoreError as e:
            self.logger.warning(f"Vector store not available: {e}")
            self.logger.warning("RAG agent will return empty results until pgvector is enabled")
            self.vector_store = None
            self.embedding_client = None
            self.vector_store_available = False
    
    def execute(self, state: AgentState, task_description: str = None) -> Dict[str, Any]:
        """
        Execute RAG retrieval process.
        
        Args:
            state: Current agent state
            task_description: Optional task description
        
        Returns:
            Dictionary with rag_results and agents_used
        """
        self.logger.info("Executing RAG agent")
        
        # Check if vector store is available
        if not self.vector_store_available:
            self.logger.warning("Vector store not available - returning empty results")
            self.logger.info("To enable RAG: Install pgvector extension (see ENABLE_PGVECTOR.md)")
            return {
                "rag_results": [],
                "rag_context": "Vector store not available. Please enable pgvector extension.",
                "rag_confidence": 0.0,
                "agents_used": ["retrieval"]
            }
        
        # Extract query from state
        question = state.get('question', '')
        messages = state.get('messages', [])
        
        # Step 1: Reformulate query if needed
        if config.QUERY_REFORMULATION_ENABLED and self.llm_client:
            search_query = generate_search_query(question, messages, self.llm_client)
            self.logger.info(f"Reformulated query: {search_query}")
        else:
            search_query = question
        
        # Step 2: Generate query embedding
        query_embedding = self.embedding_client.embed_query(search_query)
        
        # Step 3: Search vector database
        search_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=config.TOP_K,
            similarity_threshold=config.SIMILARITY_THRESHOLD
        )
        
        self.logger.info(f"Found {len(search_results)} documents above threshold")
        
        # Step 4: Deduplicate results
        search_results = deduplicate_results(search_results)
        
        # Step 5: Extract most relevant chunks
        relevant_chunks = extract_relevant_chunks(
            search_results,
            max_chunks=config.MAX_CHUNKS_IN_CONTEXT
        )
        
        # Step 6: Calculate confidence
        confidence = calculate_confidence(search_results)
        
        # Step 7: Format results
        formatted_docs = format_documents_for_context(relevant_chunks)
        
        # Return results
        return {
            "rag_results": relevant_chunks,
            "rag_context": formatted_docs,
            "rag_confidence": confidence,
            "agents_used": ["retrieval"]
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get RAG agent capabilities."""
        return {
            "name": self.agent_name,
            "description": "Retrieves relevant documents from internal knowledge base",
            "data_sources": ["Vector database (pgvector)"],
            "use_cases": [
                "Company policies and procedures",
                "Internal documentation",
                "Historical records",
                "Knowledge base articles"
            ]
        }
