"""
Text extraction worker - extracts text from various document types.
"""
import io
import logging
from typing import Dict, Any, Optional
from uuid import UUID
import asyncio
from pypdf import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation
from bs4 import BeautifulSoup

from workers.base_worker import BaseWorker
from src.core.config import settings
from src.infrastructure.storage.minio_storage import storage_service
from src.infrastructure.messaging.kafka_publisher import event_publisher

logger = logging.getLogger(__name__)


class TextExtractionWorker(BaseWorker):
    """Worker for extracting text from documents."""
    
    def __init__(self):
        super().__init__(
            topic=settings.kafka_topic_document_uploaded,
            group_id=f"{settings.kafka_consumer_group}-text-extraction",
            worker_name="TextExtractionWorker",
            max_retries=3,
            retry_delay=5
        )
    
    async def process_message(self, event_data: Dict[str, Any]):
        """
        Process document uploaded event and extract text.
        
        Args:
            event_data: Document uploaded event data
        """
        document_id = event_data.get('document_id')
        s3_key = event_data.get('s3_key')
        mime_type = event_data.get('mime_type')
        filename = event_data.get('filename')
        
        logger.info(f"Extracting text from document {document_id} ({mime_type})")
        
        try:
            # Download file from MinIO
            file_content = await self._download_file(s3_key)
            
            # Extract text based on MIME type
            extracted_text, method = await self._extract_text(
                file_content, mime_type, filename
            )
            
            # Store in database (simplified for MVP - would use proper DB connection)
            # For now, just log the result
            char_count = len(extracted_text) if extracted_text else 0
            logger.info(f"Extracted {char_count} characters from {document_id}")
            
            # TODO: Store in document_content table
            # await self._store_extracted_text(document_id, extracted_text, method)
            
            # Publish text extracted event
            await event_publisher.publish_text_extracted(
                document_id=document_id,
                extraction_method=method,
                char_count=char_count,
                language=None,  # TODO: Add language detection
                success=True
            )
            
        except Exception as e:
            logger.error(f"Text extraction failed for {document_id}: {e}")
            await event_publisher.publish_document_error(
                document_id=document_id,
                error_message=str(e),
                error_type=type(e).__name__,
                step_failed="text_extraction"
            )
            raise
    
    async def _download_file(self, s3_key: str) -> bytes:
        """
        Download file from MinIO.
        
        Args:
            s3_key: S3 key of the file
            
        Returns:
            bytes: File content
        """
        # Generate temporary download URL
        download_url = storage_service.generate_presigned_download_url(s3_key, expiration=300)
        
        # Download file using httpx (would need to add as dependency)
        # For MVP, using storage_service client directly
        response = storage_service.client.get_object(
            Bucket=storage_service.bucket_name,
            Key=s3_key
        )
        
        return response['Body'].read()
    
    async def _extract_text(
        self, 
        file_content: bytes, 
        mime_type: str,
        filename: str
    ) -> tuple[Optional[str], str]:
        """
        Extract text from file based on MIME type.
        
        Args:
            file_content: File content as bytes
            mime_type: MIME type of the file
            filename: Original filename
            
        Returns:
            tuple: (extracted_text, extraction_method)
        """
        # Run extraction in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        
        if mime_type == 'application/pdf':
            text = await loop.run_in_executor(
                None, self._extract_from_pdf, file_content
            )
            return text, 'pdf_pypdf'
        
        elif mime_type in [
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/msword'
        ]:
            text = await loop.run_in_executor(
                None, self._extract_from_docx, file_content
            )
            return text, 'docx'
        
        elif mime_type in [
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'application/vnd.ms-powerpoint'
        ]:
            text = await loop.run_in_executor(
                None, self._extract_from_pptx, file_content
            )
            return text, 'pptx'
        
        elif mime_type in ['text/plain', 'text/markdown']:
            text = file_content.decode('utf-8', errors='ignore')
            return text, 'direct'
        
        elif mime_type in ['text/html', 'application/xhtml+xml']:
            text = await loop.run_in_executor(
                None, self._extract_from_html, file_content
            )
            return text, 'html'
        
        else:
            logger.warning(f"Unsupported MIME type: {mime_type}")
            return None, 'unsupported'
    
    def _extract_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF."""
        try:
            pdf_file = io.BytesIO(file_content)
            reader = PdfReader(pdf_file)
            
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            raise
    
    def _extract_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX."""
        try:
            docx_file = io.BytesIO(file_content)
            doc = DocxDocument(docx_file)
            
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            raise
    
    def _extract_from_pptx(self, file_content: bytes) -> str:
        """Extract text from PowerPoint."""
        try:
            pptx_file = io.BytesIO(file_content)
            prs = Presentation(pptx_file)
            
            text_parts = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        text_parts.append(shape.text)
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"PPTX extraction error: {e}")
            raise
    
    def _extract_from_html(self, file_content: bytes) -> str:
        """Extract text from HTML."""
        try:
            html = file_content.decode('utf-8', errors='ignore')
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator='\n\n')
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            logger.error(f"HTML extraction error: {e}")
            raise


if __name__ == "__main__":
    # Run the worker
    from workers.base_worker import run_worker
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    worker = TextExtractionWorker()
    run_worker(worker)

