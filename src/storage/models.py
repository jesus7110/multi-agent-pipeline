"""Database models for the multi-agent system."""

from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class FileStatus(str, Enum):
    """Status of knowledge file processing."""
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    AVAILABLE = "AVAILABLE"
    FAILED = "FAILED"


class KnowledgeFile:
    """Model for knowledge file records."""
    
    def __init__(
        self,
        id: Optional[int] = None,
        filename: str = "",
        original_filename: str = "",
        file_path: str = "",
        file_size: int = 0,
        file_type: str = "",
        status: str = FileStatus.QUEUED,
        total_chunks: int = 0,
        processed_chunks: int = 0,
        metadata: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        processed_at: Optional[datetime] = None
    ):
        """Initialize knowledge file model."""
        self.id = id
        self.filename = filename
        self.original_filename = original_filename
        self.file_path = file_path
        self.file_size = file_size
        self.file_type = file_type
        self.status = status
        self.total_chunks = total_chunks
        self.processed_chunks = processed_chunks
        self.metadata = metadata or {}
        self.error_message = error_message
        self.created_at = created_at
        self.updated_at = updated_at
        self.processed_at = processed_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'status': self.status,
            'total_chunks': self.total_chunks,
            'processed_chunks': self.processed_chunks,
            'metadata': self.metadata,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'processed_at': self.processed_at.isoformat() if self.processed_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeFile':
        """Create from dictionary."""
        return cls(
            id=data.get('id'),
            filename=data.get('filename', ''),
            original_filename=data.get('original_filename', ''),
            file_path=data.get('file_path', ''),
            file_size=data.get('file_size', 0),
            file_type=data.get('file_type', ''),
            status=data.get('status', FileStatus.QUEUED),
            total_chunks=data.get('total_chunks', 0),
            processed_chunks=data.get('processed_chunks', 0),
            metadata=data.get('metadata', {}),
            error_message=data.get('error_message'),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            processed_at=data.get('processed_at')
        )
