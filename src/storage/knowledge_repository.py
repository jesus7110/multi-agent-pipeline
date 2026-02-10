"""Repository for knowledge file database operations."""

import json
from typing import List, Optional, Dict, Any
from datetime import datetime

from src.storage.database import Database
from src.storage.models import KnowledgeFile, FileStatus
from src.utils.logging import get_logger
from src.utils.exceptions import DatabaseError

logger = get_logger(__name__)


class KnowledgeFileRepository:
    """Repository for knowledge file CRUD operations."""
    
    def __init__(self, db: Database = None):
        """
        Initialize repository.
        
        Args:
            db: Database instance (creates new if not provided)
        """
        self.db = db or Database()
        self.logger = get_logger(__name__)
    
    def create(self, file: KnowledgeFile) -> int:
        """
        Create a new knowledge file record.
        
        Args:
            file: KnowledgeFile instance
        
        Returns:
            ID of created record
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO knowledge_files (
                            filename, original_filename, file_path, file_size,
                            file_type, status, metadata
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            file.filename,
                            file.original_filename,
                            file.file_path,
                            file.file_size,
                            file.file_type,
                            file.status,
                            json.dumps(file.metadata)
                        )
                    )
                    file_id = cur.fetchone()[0]
                    conn.commit()
            
            self.logger.info(f"Created knowledge file record: {file_id}")
            return file_id
        
        except Exception as e:
            self.logger.error(f"Failed to create knowledge file: {e}")
            raise DatabaseError(f"Failed to create file record: {str(e)}")
    
    def get_by_id(self, file_id: int) -> Optional[KnowledgeFile]:
        """
        Get knowledge file by ID.
        
        Args:
            file_id: File ID
        
        Returns:
            KnowledgeFile instance or None
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT id, filename, original_filename, file_path, file_size,
                               file_type, status, total_chunks, processed_chunks,
                               metadata, error_message, created_at, updated_at, processed_at
                        FROM knowledge_files
                        WHERE id = %s
                        """,
                        (file_id,)
                    )
                    row = cur.fetchone()
            
            if not row:
                return None
            
            return self._row_to_model(row)
        
        except Exception as e:
            self.logger.error(f"Failed to get knowledge file: {e}")
            raise DatabaseError(f"Failed to retrieve file: {str(e)}")
    
    def get_all(
        self,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[KnowledgeFile]:
        """
        Get all knowledge files with optional filtering.
        
        Args:
            status: Optional status filter
            limit: Maximum number of results
            offset: Offset for pagination
        
        Returns:
            List of KnowledgeFile instances
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    query = """
                        SELECT id, filename, original_filename, file_path, file_size,
                               file_type, status, total_chunks, processed_chunks,
                               metadata, error_message, created_at, updated_at, processed_at
                        FROM knowledge_files
                    """
                    params = []
                    
                    if status:
                        query += " WHERE status = %s"
                        params.append(status)
                    
                    query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
                    params.extend([limit, offset])
                    
                    cur.execute(query, params)
                    rows = cur.fetchall()
            
            return [self._row_to_model(row) for row in rows]
        
        except Exception as e:
            self.logger.error(f"Failed to get knowledge files: {e}")
            raise DatabaseError(f"Failed to retrieve files: {str(e)}")
    
    def update_status(
        self,
        file_id: int,
        status: str,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Update file status.
        
        Args:
            file_id: File ID
            status: New status
            error_message: Optional error message
        
        Returns:
            True if updated successfully
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    if status == FileStatus.AVAILABLE:
                        cur.execute(
                            """
                            UPDATE knowledge_files
                            SET status = %s, error_message = %s, processed_at = CURRENT_TIMESTAMP
                            WHERE id = %s
                            """,
                            (status, error_message, file_id)
                        )
                    else:
                        cur.execute(
                            """
                            UPDATE knowledge_files
                            SET status = %s, error_message = %s
                            WHERE id = %s
                            """,
                            (status, error_message, file_id)
                        )
                    
                    updated = cur.rowcount > 0
                    conn.commit()
            
            if updated:
                self.logger.info(f"Updated file {file_id} status to {status}")
            
            return updated
        
        except Exception as e:
            self.logger.error(f"Failed to update status: {e}")
            raise DatabaseError(f"Failed to update status: {str(e)}")
    
    def update_progress(
        self,
        file_id: int,
        total_chunks: int,
        processed_chunks: int
    ) -> bool:
        """
        Update processing progress.
        
        Args:
            file_id: File ID
            total_chunks: Total number of chunks
            processed_chunks: Number of processed chunks
        
        Returns:
            True if updated successfully
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE knowledge_files
                        SET total_chunks = %s, processed_chunks = %s
                        WHERE id = %s
                        """,
                        (total_chunks, processed_chunks, file_id)
                    )
                    updated = cur.rowcount > 0
                    conn.commit()
            
            return updated
        
        except Exception as e:
            self.logger.error(f"Failed to update progress: {e}")
            raise DatabaseError(f"Failed to update progress: {str(e)}")
    
    def delete(self, file_id: int) -> bool:
        """
        Delete knowledge file record.
        
        Args:
            file_id: File ID
        
        Returns:
            True if deleted successfully
        """
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "DELETE FROM knowledge_files WHERE id = %s",
                        (file_id,)
                    )
                    deleted = cur.rowcount > 0
                    conn.commit()
            
            if deleted:
                self.logger.info(f"Deleted knowledge file: {file_id}")
            
            return deleted
        
        except Exception as e:
            self.logger.error(f"Failed to delete knowledge file: {e}")
            raise DatabaseError(f"Failed to delete file: {str(e)}")
    
    def _row_to_model(self, row: tuple) -> KnowledgeFile:
        """Convert database row to KnowledgeFile model."""
        return KnowledgeFile(
            id=row[0],
            filename=row[1],
            original_filename=row[2],
            file_path=row[3],
            file_size=row[4],
            file_type=row[5],
            status=row[6],
            total_chunks=row[7],
            processed_chunks=row[8],
            metadata=row[9] if row[9] else {},
            error_message=row[10],
            created_at=row[11],
            updated_at=row[12],
            processed_at=row[13]
        )
