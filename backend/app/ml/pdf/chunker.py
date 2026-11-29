# developer1: aqsa malik
"""
PDF Chunking utilities for splitting long extracted text into indexed chunks.
This is a lightweight replacement to provide predictable chunk outputs for the
PDF pipeline and unit tests.
"""
from typing import List, Dict
import uuid
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger()

class PDFChunker:
    """Create simple, size-based chunks from a large text string."""

    def __init__(self, chunk_size: int = None, overlap: int = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.overlap = overlap or settings.CHUNK_OVERLAP

    def create_chunks(self, text: str, metadata: Dict) -> List[Dict]:
        """Split text into chunks by character length and return chunk dicts.

        Each chunk has keys used by the pipeline/tests: chunk_id, chunk_index, text,
        text_length, start_time (0), end_time (0), duration (0), num_segments (1), metadata.
        """
        if not text:
            return []

        step = self.chunk_size - self.overlap
        if step <= 0:
            step = max(1, self.chunk_size)

        chunks = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end].strip()

            if not chunk_text:
                if start >= len(text): # Avoid infinite loop if multiple empty chunks or end of text
                     break
                start += step
                continue # Skip empty chunks

            chunk = {
                "chunk_id": str(uuid.uuid4()),
                "chunk_index": index,
                "text": chunk_text,
                "text_length": len(chunk_text),
                # For PDFs we don't have timestamps; set to 0.0 placeholders
                "start_time": 0.0,
                "end_time": 0.0,
                "duration": 0.0,
                "num_segments": 1,
                "metadata": metadata,
            }

            chunks.append(chunk)

            index += 1
            start += step

        logger.info(
            f"Created {len(chunks)} chunks (size {self.chunk_size}, overlap {self.overlap})"
        )
        return chunks
