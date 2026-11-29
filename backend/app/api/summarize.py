from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

from app.core.config import get_settings
from app.core.utils import get_logger
from app.db.postgres import get_db, SessionLocal
from sqlalchemy.orm import Session
from app.db import crud_pdf
from app.ml.llm.summarization_engine import get_summarization_engine
from app.db.models import PDFChunk, SummaryLog

router = APIRouter(prefix="/api/summarize", tags=["Summarization"])
settings = get_settings()
logger = get_logger()

_active_pdf_summaries = set()

def _generate_pdf_summary_background(doc_id: int, summary_type: str, filename: str, title: str):
    task_key = f"{doc_id}_{summary_type}"
    db = SessionLocal()
    start_time = datetime.now()
    try:
        chunks = db.query(PDFChunk).filter(PDFChunk.document_id == doc_id).order_by(PDFChunk.chunk_index).all()
        if not chunks:
            logger.error(f"Background task: Document {doc_id} has no chunks.")
            return

        full_text = "\n".join([c.text for c in chunks])  # type: ignore
        engine = get_summarization_engine()
        result = engine.summarize_transcript(
            transcript_text=full_text,
            summary_type=summary_type,
            video_info={"title": title or filename},
        )
        if result.get("error"):
            logger.error(f"Background task summarization failed: {result['error']}")
            return
            
        process_time = (datetime.now() - start_time).total_seconds()
        
        crud_pdf.create_summary_log(
            db=db,
            document_id=doc_id,  # type: ignore
            summary_text=result["summary"],
            summary_length=summary_type,
            word_count=len(result["summary"].split()),
            processing_time=process_time,
            key_points=result.get("key_points", [])
        )
        logger.info(f"Background task: Summary for doc {doc_id} generated successfully.")
    except Exception as e:
        logger.error(f"Background task exception: {e}")
    finally:
        db.close()
        _active_pdf_summaries.discard(task_key)


class SummaryRequest(BaseModel):
    filename: Optional[str] = None
    summary_type: str = Field(default="medium", pattern="^(small|short|medium|large|detailed)$")
    document_id: Optional[int] = None
    force: Optional[bool] = False

class SummaryResponse(BaseModel):
    summary: str
    key_points: list[str]
    processing_time: float
    model: str = "llama-3-8b-local"

@router.post("/generate")
async def generate_summary(
    request: SummaryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Generate a summary for a PDF document"""
    start_time = datetime.now()
    
    # 1. Fetch Document Content
    doc = None
    if request.filename:
        doc = crud_pdf.get_pdf_document_by_filename(db, request.filename)
    elif request.document_id:
        doc = db.query(crud_pdf.PDFDocument).filter(crud_pdf.PDFDocument.id == request.document_id).first()
        
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Check cache first
    if not request.force:
        existing = db.query(SummaryLog).filter(
            SummaryLog.document_id == doc.id,
            SummaryLog.summary_length == request.summary_type
        ).order_by(SummaryLog.generated_at.desc()).first()
        
        if existing:
            logger.info(f"Returning cached PDF summary (ID: {existing.id}) for doc {doc.id}")
            return SummaryResponse(
                summary=existing.summary_text,  # type: ignore
                key_points=existing.key_points or [],  # type: ignore
                processing_time=existing.processing_time or 0.0  # type: ignore
            )

    task_key = f"{doc.id}_{request.summary_type}"
    if task_key in _active_pdf_summaries:
        return JSONResponse(status_code=202, content={"status": "processing", "message": "Summary generation is in progress in the background."})

    _active_pdf_summaries.add(task_key)
    background_tasks.add_task(
        _generate_pdf_summary_background,
        doc_id=doc.id,  # type: ignore
        summary_type=request.summary_type,
        filename=doc.filename,  # type: ignore
        title=doc.title  # type: ignore
    )
    
    return JSONResponse(status_code=202, content={"status": "processing", "message": "Summary generation started in background."})
