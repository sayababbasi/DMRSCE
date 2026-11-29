from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.models import PDFDocument, PDFChunk, QueryLog, SummaryLog, SystemMetrics
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

# ============================================
# PDF DOCUMENT OPERATIONS
# ============================================

def create_pdf_document(
    db: Session,
    filename: str,
    file_path: str,
    file_size: int,
    total_pages: int,
    total_chunks: int,
    title: Optional[str] = None,
    author: Optional[str] = None
) -> PDFDocument:
    """Create a new PDF document record"""
    db_doc = PDFDocument(
        filename=filename,
        file_path=file_path,
        file_size=file_size,
        total_pages=total_pages,
        total_chunks=total_chunks,
        title=title,
        author=author,
        status="completed",
        processed_date=datetime.now(timezone.utc)
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    return db_doc

def get_pdf_document_by_filename(db: Session, filename: str) -> Optional[PDFDocument]:
    """Get PDF document by filename"""
    return db.query(PDFDocument).filter(PDFDocument.filename == filename).first()

def get_all_pdf_documents(db: Session, skip: int = 0, limit: int = 100) -> List[PDFDocument]:
    """Get all PDF documents"""
    return db.query(PDFDocument).order_by(desc(PDFDocument.upload_date)).offset(skip).limit(limit).all()

def delete_pdf_document(db: Session, filename: str) -> bool:
    """Delete PDF document and cascading records"""
    db_doc = get_pdf_document_by_filename(db, filename)
    if db_doc:
        db.delete(db_doc)
        db.commit()
        return True
    return False

# ============================================
# CHUNK OPERATIONS
# ============================================

def create_pdf_chunks(db: Session, document_id: int, chunks: List[Dict[str, Any]]) -> int:
    """Bulk create PDF chunks"""
    db_chunks = []
    for chunk in chunks:
        embedding = chunk.get("embedding")
        db_chunk = PDFChunk(
            document_id=document_id,
            chunk_id=chunk.get("chunk_id"),
            chunk_index=chunk.get("chunk_index", 0),
            text=chunk.get("text", ""),
            embedding_dimension=len(embedding) if embedding is not None else 384
        )
        db_chunks.append(db_chunk)
    
    if db_chunks:
        db.add_all(db_chunks)
        db.commit()
    
    return len(db_chunks)

# ============================================
# LOGGING OPERATIONS
# ============================================

def create_query_log(
    db: Session,
    question: str,
    answer: str,
    confidence: float,
    total_sources: int,
    top_k: int,
    processing_time: float,
    sources: List[Dict],
    document_id: Optional[int] = None
) -> QueryLog:
    """Log a Q&A interaction"""
    log = QueryLog(
        document_id=document_id,
        question=question,
        answer=answer,
        confidence=confidence,
        total_sources=total_sources,
        top_k=top_k,
        processing_time=processing_time,
        sources=sources
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log

def create_summary_log(
    db: Session,
    document_id: int,
    summary_text: str,
    summary_length: str,
    word_count: int,
    processing_time: float,
    key_points: Optional[List[str]] = None
) -> SummaryLog:
    """Log a generated summary"""
    log = SummaryLog(
        document_id=document_id,
        summary_text=summary_text,
        summary_length=summary_length,
        word_count=word_count,
        processing_time=processing_time,
        key_points=key_points
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log

def get_recent_queries(db: Session, limit: int = 10) -> List[QueryLog]:
    """Get recent queries"""
    return db.query(QueryLog).order_by(desc(QueryLog.query_date)).limit(limit).all()

def get_system_stats(db: Session) -> Dict[str, Any]:
    """Get aggregated system stats"""
    total_docs = db.query(PDFDocument).count()
    total_queries = db.query(QueryLog).count()
    total_summaries = db.query(SummaryLog).count()
    
    return {
        "total_documents": total_docs,
        "total_queries": total_queries,
        "total_summaries": total_summaries
    }
