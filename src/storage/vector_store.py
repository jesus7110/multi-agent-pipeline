"""Vector store interface using pgvector for RAG queries."""

import json
import psycopg2
import psycopg2.extras
from pgvector.psycopg2 import register_vector
from typing import List, Dict, Any, Tuple, Optional

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import VectorStoreError

logger = get_logger(__name__)


class VectorStore:
    """Interface to pgvector for document retrieval."""
    
    def __init__(self):
        """Initialize vector store connection."""
        self.settings = get_settings()
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Establish connection to PostgreSQL with pgvector."""
        try:
            self.conn = psycopg2.connect(self.settings.database_url)
            register_vector(self.conn)
            logger.info("Connected to vector store")
        except Exception as e:
            logger.error(f"Failed to connect to vector store: {e}")
            raise VectorStoreError(f"Vector store connection failed: {str(e)}")
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        similarity_threshold: float = 0.7,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents using vector similarity.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0-1)
            filter_metadata: Optional metadata filters
        
        Returns:
            List of matching documents with metadata and scores
        """
        try:
            with self.conn.cursor() as cur:
                # Build query
                query = """
                SELECT 
                    id,
                    content,
                    metadata,
                    1 - (embedding <=> %s::vector) as similarity
                FROM documents
                WHERE 1 - (embedding <=> %s::vector) >= %s
                """
                
                params = [query_embedding, query_embedding, similarity_threshold]
                
                # Add metadata filters if provided
                if filter_metadata:
                    for key, value in filter_metadata.items():
                        query += f" AND metadata->>'{key}' = %s"
                        params.append(str(value))
                
                query += " ORDER BY embedding <=> %s::vector LIMIT %s"
                params.extend([query_embedding, top_k])
                
                # Execute query
                cur.execute(query, params)
                results = cur.fetchall()
                
                # Format results
                documents = []
                for row in results:
                    documents.append({
                        'id': row[0],
                        'content': row[1],
                        'metadata': row[2],
                        'similarity_score': float(row[3])
                    })
                
                logger.info(f"Found {len(documents)} documents above threshold {similarity_threshold}")
                return documents
        
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            raise VectorStoreError(f"Search failed: {str(e)}")
    
    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        embeddings: List[List[float]]
    ) -> List[int]:
        """
        Add documents with embeddings to the vector store.
        
        Args:
            documents: List of document dicts with 'content' and 'metadata'
            embeddings: List of embedding vectors
        
        Returns:
            List of inserted document IDs
        """
        if len(documents) != len(embeddings):
            raise VectorStoreError("Number of documents must match number of embeddings")
        
        try:
            inserted_ids = []
            
            with self.conn.cursor() as cur:
                for doc, embedding in zip(documents, embeddings):
                    # Convert metadata dict to JSON for JSONB column
                    metadata_json = psycopg2.extras.Json(doc.get('metadata', {}))
                    
                    cur.execute(
                        """
                        INSERT INTO documents (content, metadata, embedding)
                        VALUES (%s, %s, %s::vector)
                        RETURNING id
                        """,
                        (doc['content'], metadata_json, embedding)
                    )
                    inserted_ids.append(cur.fetchone()[0])
            
            self.conn.commit()
            logger.info(f"Inserted {len(inserted_ids)} documents")
            
            return inserted_ids
        
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Failed to add documents: {e}")
            raise VectorStoreError(f"Document insertion failed: {str(e)}")
    
    def delete_document(self, document_id: int) -> bool:
        """
        Delete a document by ID.
        
        Args:
            document_id: Document ID to delete
        
        Returns:
            True if deleted successfully
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("DELETE FROM documents WHERE id = %s", (document_id,))
                deleted = cur.rowcount > 0
            
            self.conn.commit()
            
            if deleted:
                logger.info(f"Deleted document {document_id}")
            else:
                logger.warning(f"Document {document_id} not found")
            
            return deleted
        
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Failed to delete document: {e}")
            raise VectorStoreError(f"Document deletion failed: {str(e)}")
    
    def get_document_count(self) -> int:
        """
        Get total number of documents in the store.
        
        Returns:
            Document count
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM documents")
                count = cur.fetchone()[0]
            
            return count
        
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            raise VectorStoreError(f"Count query failed: {str(e)}")
    
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Vector store connection closed")
