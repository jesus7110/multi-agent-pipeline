"""Text chunking utilities for splitting documents into manageable pieces."""

from typing import List, Dict, Any
import re

from src.utils.logging import get_logger

logger = get_logger(__name__)


class TextChunker:
    """Split text into chunks for embedding and retrieval."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separator: str = "\n\n"
    ):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
            separator: Primary separator for splitting text
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separator = separator
        self.logger = get_logger(__name__)
    
    def chunk_text(
        self,
        text: str,
        metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Split text into chunks with metadata.
        
        Args:
            text: Text content to chunk
            metadata: Optional metadata to attach to each chunk
        
        Returns:
            List of chunk dictionaries with content and metadata
        """
        if not text or not text.strip():
            self.logger.warning("Empty text provided for chunking")
            return []
        
        self.logger.info(f"Chunking text of length {len(text)}")
        
        # Split by primary separator
        splits = text.split(self.separator)
        
        chunks = []
        current_chunk = ""
        chunk_index = 0
        
        for split in splits:
            split = split.strip()
            if not split:
                continue
            
            # If adding this split would exceed chunk size
            if len(current_chunk) + len(split) + len(self.separator) > self.chunk_size:
                # Save current chunk if it has content
                if current_chunk:
                    chunks.append(self._create_chunk(
                        current_chunk,
                        chunk_index,
                        metadata
                    ))
                    chunk_index += 1
                    
                    # Start new chunk with overlap
                    overlap_text = self._get_overlap(current_chunk)
                    current_chunk = overlap_text + split
                else:
                    # Split is too large, need to split it further
                    sub_chunks = self._split_large_text(split, chunk_index, metadata)
                    chunks.extend(sub_chunks)
                    chunk_index += len(sub_chunks)
                    current_chunk = ""
            else:
                # Add to current chunk
                if current_chunk:
                    current_chunk += self.separator + split
                else:
                    current_chunk = split
        
        # Add final chunk
        if current_chunk:
            chunks.append(self._create_chunk(
                current_chunk,
                chunk_index,
                metadata
            ))
        
        self.logger.info(f"Created {len(chunks)} chunks")
        
        return chunks
    
    def _create_chunk(
        self,
        content: str,
        index: int,
        base_metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Create a chunk dictionary with content and metadata.
        
        Args:
            content: Chunk text content
            index: Chunk index
            base_metadata: Base metadata to include
        
        Returns:
            Chunk dictionary
        """
        metadata = base_metadata.copy() if base_metadata else {}
        metadata['chunk_index'] = index
        metadata['chunk_size'] = len(content)
        
        return {
            'content': content.strip(),
            'metadata': metadata
        }
    
    def _get_overlap(self, text: str) -> str:
        """
        Get overlap text from the end of a chunk.
        
        Args:
            text: Source text
        
        Returns:
            Overlap text
        """
        if len(text) <= self.chunk_overlap:
            return text
        
        # Try to find a sentence boundary for cleaner overlap
        overlap_text = text[-self.chunk_overlap:]
        
        # Look for sentence ending
        sentence_end = re.search(r'[.!?]\s+', overlap_text)
        if sentence_end:
            return overlap_text[sentence_end.end():]
        
        return overlap_text
    
    def _split_large_text(
        self,
        text: str,
        start_index: int,
        metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Split text that's larger than chunk_size into multiple chunks.
        
        Args:
            text: Large text to split
            start_index: Starting chunk index
            metadata: Metadata to attach
        
        Returns:
            List of chunks
        """
        chunks = []
        
        # Split by sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        current_chunk = ""
        chunk_index = start_index
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) > self.chunk_size:
                if current_chunk:
                    chunks.append(self._create_chunk(
                        current_chunk,
                        chunk_index,
                        metadata
                    ))
                    chunk_index += 1
                
                # If single sentence is too large, split by words
                if len(sentence) > self.chunk_size:
                    word_chunks = self._split_by_words(sentence, chunk_index, metadata)
                    chunks.extend(word_chunks)
                    chunk_index += len(word_chunks)
                    current_chunk = ""
                else:
                    current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        if current_chunk:
            chunks.append(self._create_chunk(
                current_chunk,
                chunk_index,
                metadata
            ))
        
        return chunks
    
    def _split_by_words(
        self,
        text: str,
        start_index: int,
        metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Split text by words when sentences are too large.
        
        Args:
            text: Text to split
            start_index: Starting chunk index
            metadata: Metadata to attach
        
        Returns:
            List of chunks
        """
        words = text.split()
        chunks = []
        current_chunk = ""
        chunk_index = start_index
        
        for word in words:
            if len(current_chunk) + len(word) + 1 > self.chunk_size:
                if current_chunk:
                    chunks.append(self._create_chunk(
                        current_chunk,
                        chunk_index,
                        metadata
                    ))
                    chunk_index += 1
                    current_chunk = word
                else:
                    # Single word is too large, just add it
                    chunks.append(self._create_chunk(
                        word,
                        chunk_index,
                        metadata
                    ))
                    chunk_index += 1
            else:
                current_chunk += " " + word if current_chunk else word
        
        if current_chunk:
            chunks.append(self._create_chunk(
                current_chunk,
                chunk_index,
                metadata
            ))
        
        return chunks


def chunk_documents(
    documents: List[Dict[str, Any]],
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> List[Dict[str, Any]]:
    """
    Convenience function to chunk multiple documents.
    
    Args:
        documents: List of document dicts with 'text' and 'metadata'
        chunk_size: Target chunk size
        chunk_overlap: Overlap between chunks
    
    Returns:
        List of all chunks from all documents
    """
    chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    
    all_chunks = []
    for doc in documents:
        text = doc.get('text', '')
        metadata = doc.get('metadata', {})
        
        chunks = chunker.chunk_text(text, metadata)
        all_chunks.extend(chunks)
    
    return all_chunks
