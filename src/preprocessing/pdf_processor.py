"""PDF processing utilities for extracting text and metadata."""

import os
from typing import Dict, Any, List
from pathlib import Path
import PyPDF2
from datetime import datetime

from src.utils.logging import get_logger
from src.utils.exceptions import ProcessingError

logger = get_logger(__name__)


class PDFProcessor:
    """Process PDF files and extract text content."""
    
    def __init__(self):
        """Initialize PDF processor."""
        self.logger = get_logger(__name__)
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from PDF file.
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Extracted text content
        
        Raises:
            ProcessingError: If extraction fails
        """
        try:
            self.logger.info(f"Extracting text from PDF: {file_path}")
            
            if not os.path.exists(file_path):
                raise ProcessingError(f"File not found: {file_path}")
            
            text_content = []
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                self.logger.info(f"Processing {num_pages} pages")
                
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text = page.extract_text()
                    
                    if text.strip():
                        text_content.append(text)
            
            full_text = "\n\n".join(text_content)
            
            self.logger.info(f"Extracted {len(full_text)} characters from PDF")
            
            return full_text
        
        except Exception as e:
            self.logger.error(f"Failed to extract text from PDF: {e}")
            raise ProcessingError(f"PDF text extraction failed: {str(e)}")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from PDF file.
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Dictionary containing PDF metadata
        """
        try:
            metadata = {
                'file_path': file_path,
                'file_name': os.path.basename(file_path),
                'file_size': os.path.getsize(file_path),
                'extracted_at': datetime.now().isoformat()
            }
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Basic info
                metadata['num_pages'] = len(pdf_reader.pages)
                
                # PDF metadata
                pdf_info = pdf_reader.metadata
                if pdf_info:
                    metadata['title'] = pdf_info.get('/Title', '')
                    metadata['author'] = pdf_info.get('/Author', '')
                    metadata['subject'] = pdf_info.get('/Subject', '')
                    metadata['creator'] = pdf_info.get('/Creator', '')
                    metadata['producer'] = pdf_info.get('/Producer', '')
                    
                    # Convert dates if present
                    if '/CreationDate' in pdf_info:
                        metadata['creation_date'] = str(pdf_info['/CreationDate'])
                    if '/ModDate' in pdf_info:
                        metadata['modification_date'] = str(pdf_info['/ModDate'])
            
            self.logger.info(f"Extracted metadata from PDF: {metadata['num_pages']} pages")
            
            return metadata
        
        except Exception as e:
            self.logger.error(f"Failed to extract metadata: {e}")
            # Return basic metadata even if full extraction fails
            return {
                'file_path': file_path,
                'file_name': os.path.basename(file_path),
                'file_size': os.path.getsize(file_path),
                'extracted_at': datetime.now().isoformat(),
                'error': str(e)
            }
    
    def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Process PDF file and extract both text and metadata.
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Dictionary with 'text' and 'metadata' keys
        """
        try:
            text = self.extract_text(file_path)
            metadata = self.extract_metadata(file_path)
            
            return {
                'text': text,
                'metadata': metadata,
                'success': True
            }
        
        except Exception as e:
            self.logger.error(f"PDF processing failed: {e}")
            return {
                'text': '',
                'metadata': self.extract_metadata(file_path),
                'success': False,
                'error': str(e)
            }
