# developer1: aqsa malik
"""
Complete PDF Processing Pipeline - AI Developer 1
backend/app/ml/pdf/pdf_pipeline.py
"""

from typing import Dict
from app.core.utils import get_logger
from app.ml.pdf.chunker import PDFChunker
from app.ml.pdf.pdf_parser import PDFParser

logger = get_logger()

class PDFProcessor:
    """Complete PDF processing pipeline"""

    def __init__(self):
        self.parser = PDFParser()
        self.chunker = PDFChunker()
        logger.info("PDF Processor initialized")

    def process_pdf(self, pdf_path: str) -> Dict:
        """
        Complete pipeline:
        1. Extract text and metadata
        2. Identify sections
        3. Create chunks
        """
        logger.info(f"Processing PDF: {pdf_path}")

        # Step 1: Extract
        extracted = self.parser.extract_text_and_metadata(pdf_path)

        # Step 2: Identify sections
        sections = self.parser.identify_sections(extracted["full_text"])

        # Step 3: Create chunks
        chunks = self.chunker.create_chunks(
            extracted["full_text"], extracted["metadata"]
        )

        result = {
            "metadata": extracted["metadata"],
            "sections": sections,
            "chunks": chunks,
            "total_chunks": len(chunks),
            "total_characters": len(extracted["full_text"]),
        }

        logger.info(f"PDF processed: {len(chunks)} chunks created")
        return result
