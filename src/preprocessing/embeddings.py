"""Embedding generation utilities using Google Gemini."""

from typing import List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential

from google import genai
from google.genai import types

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import EmbeddingError

logger = get_logger(__name__)


class EmbeddingGenerator:
    """Generate embeddings using Google Gemini embedding models."""
    
    def __init__(self, model: str = None):
        """
        Initialize embedding generator.
        
        Args:
            model: Embedding model name (defaults to settings)
        """
        self.settings = get_settings()
        self.model_name = model or self.settings.embedding_model
        self.client = genai.Client(api_key=self.settings.gemini_api_key)
        self.logger = get_logger(__name__)
        
        self.logger.info(f"Initialized embedding generator with model {self.model_name}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector as list of floats
        
        Raises:
            EmbeddingError: If embedding generation fails
        """
        try:
            if not text or not text.strip():
                raise EmbeddingError("Cannot generate embedding for empty text")
            
            # Truncate if too long (Gemini has token limits)
            max_chars = 10000
            if len(text) > max_chars:
                self.logger.warning(f"Text too long ({len(text)} chars), truncating to {max_chars}")
                text = text[:max_chars]
            
            result = self.client.models.embed_content(
                model=self.model_name,
                contents=text
            )
            
            embedding = result.embeddings[0].values
            
            return embedding
        
        except Exception as e:
            self.logger.error(f"Failed to generate embedding: {e}")
            raise EmbeddingError(f"Embedding generation failed: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 100
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process per batch
        
        Returns:
            List of embedding vectors
        
        Raises:
            EmbeddingError: If embedding generation fails
        """
        try:
            if not texts:
                return []
            
            self.logger.info(f"Generating embeddings for {len(texts)} texts")
            
            all_embeddings = []
            
            # Process in batches
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Filter out empty texts
                valid_batch = []
                valid_indices = []
                for idx, text in enumerate(batch):
                    if text and text.strip():
                        # Truncate if needed
                        max_chars = 10000
                        if len(text) > max_chars:
                            text = text[:max_chars]
                        valid_batch.append(text)
                        valid_indices.append(idx)
                
                if not valid_batch:
                    self.logger.warning(f"Batch {i//batch_size + 1} has no valid texts")
                    continue
                
                # Generate embeddings for batch
                result = self.client.models.embed_content(
                    model=self.model_name,
                    contents=valid_batch
                )
                
                batch_embeddings = [emb.values for emb in result.embeddings]
                all_embeddings.extend(batch_embeddings)
                
                self.logger.info(
                    f"Processed batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}"
                )
            
            self.logger.info(f"Generated {len(all_embeddings)} embeddings")
            
            return all_embeddings
        
        except Exception as e:
            self.logger.error(f"Batch embedding generation failed: {e}")
            raise EmbeddingError(f"Batch embedding failed: {str(e)}")
    
    def embed_chunks(
        self,
        chunks: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Generate embeddings for text chunks.
        
        Args:
            chunks: List of chunk dicts with 'content' and 'metadata'
            batch_size: Batch size for processing
        
        Returns:
            List of chunks with added 'embedding' field
        """
        try:
            # Extract text content
            texts = [chunk['content'] for chunk in chunks]
            
            # Generate embeddings
            embeddings = self.generate_embeddings_batch(texts, batch_size)
            
            # Add embeddings to chunks
            embedded_chunks = []
            for chunk, embedding in zip(chunks, embeddings):
                chunk_with_embedding = chunk.copy()
                chunk_with_embedding['embedding'] = embedding
                embedded_chunks.append(chunk_with_embedding)
            
            return embedded_chunks
        
        except Exception as e:
            self.logger.error(f"Failed to embed chunks: {e}")
            raise EmbeddingError(f"Chunk embedding failed: {str(e)}")


def generate_query_embedding(query: str, model: str = None) -> List[float]:
    """
    Convenience function to generate embedding for a query.
    
    Args:
        query: Query text
        model: Optional model name
    
    Returns:
        Query embedding vector
    """
    generator = EmbeddingGenerator(model=model)
    return generator.generate_embedding(query)
