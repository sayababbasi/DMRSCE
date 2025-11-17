# PDF Text Extraction-Aqsa Malik-14-11-2025
"""
PDF Text Extraction - AI Developer 1
backend/app/ml/pdf/pdf_parser.py
"""
import fitz  # PyMuPDF
from typing import Dict
import re
from pathlib import Path
from loguru import logger

class PDFParser:
    """Extract text and metadata from PDFs"""
    
    def extract_text_and_metadata(self, pdf_path: str) -> Dict:
        """Extract complete PDF content"""
        try:
            doc = fitz.open(pdf_path)
            
            metadata = {
                "title": doc.metadata.get("title", "Unknown") or Path(pdf_path).stem,
                "author": doc.metadata.get("author", "Unknown") or "Unknown",
                "subject": doc.metadata.get("subject", ""),
                "pages": len(doc),
                "filename": Path(pdf_path).name,
                "file_size": Path(pdf_path).stat().st_size
            }
            
            full_text = ""
            page_contents = []
            
            for page_num, page in enumerate(doc, start=1):
                text = page.get_text("text")
                cleaned = self._clean_page_text(text)
                
                page_contents.append({
                    "page_number": page_num,
                    "text": cleaned,
                    "char_count": len(cleaned)
                })
                
                full_text += f"\n[Page {page_num}]\n{cleaned}\n"
            
            doc.close()
            
            logger.info(f"Extracted {len(page_contents)} pages from {metadata['filename']}")
            
            return {
                "metadata": metadata,
                "full_text": full_text,
                "pages": page_contents
            }
            
        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            raise Exception(f"Failed to extract PDF: {str(e)}")
    
    def _clean_page_text(self, text: str) -> str:
        """Clean page text"""
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'^\d+\s*$', '', text, flags=re.MULTILINE)
        return text.strip()
    
    def identify_sections(self, text: str) -> Dict[str, int]:
        """Identify research paper sections"""
        sections = {}
        
        patterns = {
            "Abstract": r"(?i)abstract\s*[:\n]",
            "Introduction": r"(?i)(?:1\.?\s*)?introduction\s*[:\n]",
            "Methodology": r"(?i)(?:methodology|methods)\s*[:\n]",
            "Results": r"(?i)results\s*[:\n]",
            "Discussion": r"(?i)discussion\s*[:\n]",
            "Conclusion": r"(?i)conclusion\s*[:\n]",
            "References": r"(?i)references\s*[:\n]"
        }
        
        for section_name, pattern in patterns.items():
            match = re.search(pattern, text)
            if match:
                sections[section_name] = match.start()
                logger.debug(f"Found section: {section_name}")
        
        return sections
