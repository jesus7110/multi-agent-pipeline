"""Embedding client for Google Gemini."""

from typing import List
from tenacity import retry, stop_after_attempt, wait_exponential

from google import genai

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import EmbeddingError

logger = get_logger(__name__)


class EmbeddingClient:
    """Client for generating embeddings using Google Gemini."""
    
    def __init__(self, model: str = None):
        """
        Initialize embedding client.
        
        Args:
            model: Embedding model name (defaults to settings)
        """
        self.settings = get_settings()
        self.model = model or self.settings.embedding_model
        
        # Configure Gemini client
        self.client = genai.Client(api_key=self.settings.gemini_api_key)
        
        logger.info(f"Initialized Gemini embedding client with model {self.model}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def embed_query(self, text: str) -> List[float]:
        """
        Generate embedding for a query text.
        
        Args:
            text: Query text to embed
        
        Returns:
            Embedding vector as list of floats
        """
        try:
            result = self.client.models.embed_content(
                model=self.model,
                contents=text
            )
            
            embedding = result.embeddings[0].values
            logger.debug(f"Generated query embedding of dimension {len(embedding)}")
            
            return embedding
        
        except Exception as e:
            logger.error(f"Query embedding failed: {e}")
            raise EmbeddingError(f"Failed to generate query embedding: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple documents.
        
        Args:
            texts: List of document texts to embed
        
        Returns:
            List of embedding vectors
        """
        try:
            embeddings = []
            
            # Process in batches for safety
            batch_size = 100
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Generate embeddings for batch
                for text in batch:
                    result = self.client.models.embed_content(
                        model=self.model,
                        contents=text
                    )
                    embeddings.append(result.embeddings[0].values)
                
                logger.debug(f"Generated embeddings for batch {i//batch_size + 1}")
            
            logger.info(f"Generated {len(embeddings)} document embeddings")
            
            return embeddings
        
        except Exception as e:
            logger.error(f"Document embedding failed: {e}")
            raise EmbeddingError(f"Failed to generate document embeddings: {str(e)}")
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings from this model.
        
        Returns:
            Embedding dimension
        """
        # Gemini embedding models produce 768-dimensional embeddings
        # You can verify this by generating a test embedding
        try:
            test_embedding = self.embed_query("test")
            return len(test_embedding)
        except Exception:
            # Default for Gemini embedding models
            return 768
