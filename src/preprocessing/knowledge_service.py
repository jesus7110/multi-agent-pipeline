"""Service for processing knowledge files."""

import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from src.preprocessing.pdf_processor import PDFProcessor
from src.preprocessing.chunking import TextChunker
from src.preprocessing.embeddings import EmbeddingGenerator
from src.storage.knowledge_repository import KnowledgeFileRepository
from src.storage.vector_store import VectorStore
from src.storage.models import KnowledgeFile, FileStatus
from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import ProcessingError

logger = get_logger(__name__)


class KnowledgeService:
    """Service for managing knowledge file processing."""
    
    def __init__(self):
        """Initialize knowledge service."""
        self.settings = get_settings()
        self.repository = KnowledgeFileRepository()
        
        # Try to initialize vector store, but continue if pgvector is not available
        try:
            self.vector_store = VectorStore()
            self.logger = get_logger(__name__)
            self.logger.info("Vector store initialized successfully")
        except Exception as e:
            self.logger = get_logger(__name__)
            self.logger.warning(f"Vector store not available: {e}")
            self.logger.warning("Knowledge files will be tracked but embeddings won't be stored")
            self.vector_store = None
        
        self.pdf_processor = PDFProcessor()
        self.chunker = TextChunker(chunk_size=1000, chunk_overlap=200)
        self.embedding_generator = EmbeddingGenerator()
        self.logger = get_logger(__name__)
        
        # Create upload directory if it doesn't exist
        self.upload_dir = Path("uploads")
        self.upload_dir.mkdir(exist_ok=True)
    
    def upload_file(
        self,
        file_content: bytes,
        original_filename: str,
        file_type: str = "application/pdf"
    ) -> Dict[str, Any]:
        """
        Upload and queue a file for processing.
        
        Args:
            file_content: File content as bytes
            original_filename: Original filename
            file_type: MIME type
        
        Returns:
            Dictionary with file info and status
        """
        try:
            # Generate unique filename
            file_ext = Path(original_filename).suffix
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = self.upload_dir / unique_filename
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            file_size = len(file_content)
            
            self.logger.info(f"Saved file: {file_path} ({file_size} bytes)")
            
            # Create database record
            knowledge_file = KnowledgeFile(
                filename=unique_filename,
                original_filename=original_filename,
                file_path=str(file_path),
                file_size=file_size,
                file_type=file_type,
                status=FileStatus.QUEUED,
                metadata={
                    'uploaded_at': datetime.now().isoformat()
                }
            )
            
            file_id = self.repository.create(knowledge_file)
            knowledge_file.id = file_id
            
            self.logger.info(f"Created knowledge file record: {file_id}")
            
            return {
                'id': file_id,
                'filename': original_filename,
                'status': FileStatus.QUEUED,
                'message': 'File uploaded successfully and queued for processing'
            }
        
        except Exception as e:
            self.logger.error(f"File upload failed: {e}")
            raise ProcessingError(f"Failed to upload file: {str(e)}")
    
    def process_file(self, file_id: int) -> Dict[str, Any]:
        """
        Process a knowledge file: extract text, chunk, embed, and store.
        
        Args:
            file_id: Knowledge file ID
        
        Returns:
            Processing result dictionary
        """
        try:
            # Get file record
            knowledge_file = self.repository.get_by_id(file_id)
            if not knowledge_file:
                raise ProcessingError(f"File not found: {file_id}")
            
            # Update status to PROCESSING
            self.repository.update_status(file_id, FileStatus.PROCESSING)
            
            self.logger.info(f"Processing file: {knowledge_file.original_filename}")
            
            # Step 1: Extract text from PDF
            pdf_result = self.pdf_processor.process_pdf(knowledge_file.file_path)
            
            if not pdf_result['success']:
                error_msg = pdf_result.get('error', 'Unknown error')
                self.repository.update_status(file_id, FileStatus.FAILED, error_msg)
                return {
                    'success': False,
                    'error': error_msg
                }
            
            text = pdf_result['text']
            pdf_metadata = pdf_result['metadata']
            
            # Step 2: Chunk the text
            base_metadata = {
                'file_id': file_id,
                'source': knowledge_file.original_filename,
                'file_path': knowledge_file.file_path,
                **pdf_metadata
            }
            
            chunks = self.chunker.chunk_text(text, base_metadata)
            
            if not chunks:
                error_msg = "No chunks generated from PDF"
                self.repository.update_status(file_id, FileStatus.FAILED, error_msg)
                return {
                    'success': False,
                    'error': error_msg
                }
            
            total_chunks = len(chunks)
            self.repository.update_progress(file_id, total_chunks, 0)
            
            self.logger.info(f"Generated {total_chunks} chunks")
            
            # Step 3 & 4: Generate embeddings and store (only if vector store is available)
            if self.vector_store:
                # Step 3: Generate embeddings
                embedded_chunks = self.embedding_generator.embed_chunks(chunks, batch_size=50)
                
                # Step 4: Store in vector database
                documents = []
                embeddings = []
                
                for chunk in embedded_chunks:
                    documents.append({
                        'content': chunk['content'],
                        'metadata': {
                            **chunk['metadata'],
                            'file_id': file_id
                        }
                    })
                    embeddings.append(chunk['embedding'])
                
                # Insert into vector store
                inserted_ids = self.vector_store.add_documents(documents, embeddings)
                
                self.logger.info(f"Inserted {len(inserted_ids)} chunks into vector store")
            else:
                self.logger.warning(f"Vector store not available - skipping embedding storage for file {file_id}")
                self.logger.info(f"File metadata and chunks tracked, but not searchable via RAG")
            
            # Update progress
            self.repository.update_progress(file_id, total_chunks, total_chunks)
            
            # Update status to AVAILABLE
            self.repository.update_status(file_id, FileStatus.AVAILABLE)
            
            return {
                'success': True,
                'file_id': file_id,
                'chunks_processed': total_chunks,
                'status': FileStatus.AVAILABLE
            }
        
        except Exception as e:
            self.logger.error(f"File processing failed: {e}")
            
            # Update status to FAILED
            try:
                self.repository.update_status(
                    file_id,
                    FileStatus.FAILED,
                    str(e)
                )
            except:
                pass
            
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_file(self, file_id: int) -> Optional[Dict[str, Any]]:
        """
        Get knowledge file information.
        
        Args:
            file_id: File ID
        
        Returns:
            File information dictionary or None
        """
        try:
            knowledge_file = self.repository.get_by_id(file_id)
            
            if not knowledge_file:
                return None
            
            return knowledge_file.to_dict()
        
        except Exception as e:
            self.logger.error(f"Failed to get file: {e}")
            raise ProcessingError(f"Failed to retrieve file: {str(e)}")
    
    def list_files(
        self,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        List knowledge files.
        
        Args:
            status: Optional status filter
            limit: Maximum results
            offset: Pagination offset
        
        Returns:
            Dictionary with files list and metadata
        """
        try:
            files = self.repository.get_all(status, limit, offset)
            
            return {
                'files': [f.to_dict() for f in files],
                'count': len(files),
                'limit': limit,
                'offset': offset
            }
        
        except Exception as e:
            self.logger.error(f"Failed to list files: {e}")
            raise ProcessingError(f"Failed to list files: {str(e)}")
    
    def delete_file(self, file_id: int) -> bool:
        """
        Delete a knowledge file and its chunks.
        
        Args:
            file_id: File ID
        
        Returns:
            True if deleted successfully
        """
        try:
            # Get file info
            knowledge_file = self.repository.get_by_id(file_id)
            
            if not knowledge_file:
                return False
            
            # Delete from database (cascade will delete chunks)
            deleted = self.repository.delete(file_id)
            
            # Delete physical file
            if deleted and os.path.exists(knowledge_file.file_path):
                os.remove(knowledge_file.file_path)
                self.logger.info(f"Deleted physical file: {knowledge_file.file_path}")
            
            return deleted
        
        except Exception as e:
            self.logger.error(f"Failed to delete file: {e}")
            raise ProcessingError(f"Failed to delete file: {str(e)}")
