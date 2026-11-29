from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import shutil
import os
import uuid
from datetime import datetime
from pathlib import Path

from app.core.config import get_settings
from app.core.utils import get_logger
from app.db.postgres import get_db
from sqlalchemy.orm import Session
from app.db import crud_pdf

from app.ml.pdf.pdf_pipeline import PDFProcessor
from app.ml.embeddings.embedder import get_embedder
from app.db.qdrant_client import QdrantVectorStore
from app.ml.rag.retrieval_engine import Reranker, ContextOptimizer
from app.ml.llm.qa_chain import get_qa_chain
from app.ml.llm.query_agent import get_query_agent

router = APIRouter(prefix="/api/pdf", tags=["PDF Intelligence"])
settings = get_settings()
logger = get_logger()

# Initialize components
pdf_processor = PDFProcessor()
# embedder initialized on demand
# vector_store initialized on demand

# ==========================================
# SCHEMAS
# ==========================================

class UploadResponse(BaseModel):
    filename: str
    status: str
    total_chunks: int
    total_pages: int
    message: str
    document_id: int
    processing_time: Optional[float] = None

class SourceInfo(BaseModel):
    text: str
    page: Optional[int] = None
    similarity: float

class QuestionRequest(BaseModel):
    question: str
    filename: Optional[str] = None
    document_id: Optional[int] = None
    top_k: int = 5
    chat_history: Optional[List[Dict[str, str]]] = None


class QuestionResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    confidence: float
    total_sources: int
    processing_time: Optional[float] = None

# ==========================================
# ROUTES
# ==========================================

@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process a PDF file"""
    start_time = datetime.now()
    
    # Validation
    if not file.filename.lower().endswith('.pdf'):  # type: ignore
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    # Check if a PDF with the same filename already exists, and if so, delete it first to support overwrite
    existing_doc = crud_pdf.get_pdf_document_by_filename(db, file.filename)  # type: ignore
    if existing_doc:
        logger.info(f"PDF {file.filename} already exists in DB. Overwriting and deleting the old record.")
        try:
            # 1. Delete Qdrant vectors
            vector_store = QdrantVectorStore()
            client = vector_store._get_client()
            vector_store.ensure_collection_exists()
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            filter_condition = Filter(
                must=[
                    FieldCondition(
                        key="document_filename",
                        match=MatchValue(value=file.filename)  # type: ignore
                    )
                ]
            )
            
            point_ids = []
            offset = None
            while True:
                res = client.scroll(
                    collection_name=vector_store.collection_name,
                    scroll_filter=filter_condition,
                    offset=offset,
                    limit=100,
                    with_payload=False,
                    with_vectors=False
                )
                points, next_offset = res
                point_ids.extend([p.id for p in points])
                if next_offset is None:
                    break
                offset = next_offset
                
            if point_ids:
                vector_store.delete_points(point_ids)
                logger.info(f"Deleted {len(point_ids)} points from Qdrant for duplicate PDF {file.filename}")
        except Exception as q_err:
            logger.warning(f"Could not delete old Qdrant points during overwrite: {q_err}")

        # 2. Delete file on disk if exists
        if existing_doc.file_path and os.path.exists(existing_doc.file_path):  # type: ignore
            try:
                os.remove(existing_doc.file_path)  # type: ignore
            except Exception as file_err:
                logger.warning(f"Could not delete old PDF file from disk: {file_err}")

        # 3. Delete postgres record
        crud_pdf.delete_pdf_document(db, file.filename)  # type: ignore

    # Save file
    upload_dir = settings.UPLOAD_DIR / "pdfs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    safe_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = upload_dir / safe_filename
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        file_size = os.path.getsize(file_path)
        logger.info(f"Saved PDF to {file_path} ({file_size} bytes)")
        
        # Process PDF
        # 1. Parse & Chunk
        processed = pdf_processor.process_pdf(str(file_path))
        chunks = processed["chunks"]
        metadata = processed["metadata"]
        
        # 2. Create DB Record
        db_doc = crud_pdf.create_pdf_document(
            db=db,
            filename=file.filename, # Use original filename for display  # type: ignore
            file_path=str(file_path),
            file_size=file_size,
            total_pages=metadata.get("pages", 0),
            total_chunks=len(chunks),
            title=metadata.get("title"),
            author=metadata.get("author")
        )
        
        # 3. Embed Chunks
        embedder = get_embedder()
        embedded_chunks = embedder.embed_chunks(
            chunks=chunks,
            batch_size=32,
            memory_efficient=True
        )
        
        # 4. Index in Qdrant
        vector_store = QdrantVectorStore()
        index_result = vector_store.index_pdf_chunks(
            chunks=embedded_chunks,
            document_metadata={
                "filename": file.filename,
                "title": metadata.get("title"),
                "document_id": db_doc.id
            } # Pass metadata for filtering
        )
        
        # 5. Store chunks in DB (optional but good for backup/display)
        # We need to map embedding to list or remove it to save space in Postgres if plain text is enough
        # The crud_pdf.create_pdf_chunks expects chunk dicts.
        # We should create copies without heavy embeddings if we don't store them in PG (Chunk model has no embedding column usually, wait, checked models.py, it DOES NOT have embedding column, wait let me check Step 100 output)
        # PDFChunk in Step 100 modification:
        # text = Column(Text, nullable=False)
        # embedding_dimension = Column(Integer)
        # It does NOT have embedding column. Good.
        crud_pdf.create_pdf_chunks(db, db_doc.id, chunks)  # type: ignore
        
        process_time = (datetime.now() - start_time).total_seconds()
        
        return UploadResponse(
            filename=file.filename,  # type: ignore
            status="completed",
            total_chunks=len(chunks),
            total_pages=metadata.get("pages", 0),
            message="PDF uploaded and processed successfully",
            document_id=db_doc.id,  # type: ignore
            processing_time=process_time
        )
        
    except Exception as e:
        logger.error(f"Error processing PDF: {str(e)}")
        # Clean up file if failed
        if file_path.exists():
            try:
                os.remove(file_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.post("/ask", response_model=QuestionResponse)
async def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db)
):
    """Ask a question about a specific PDF"""
    start_time = datetime.now()
    
    if not request.filename and not request.document_id:
        raise HTTPException(status_code=400, detail="Must provide filename or document_id")
    
    try:
        # Resolve document
        if request.document_id:
            # We assume ID is correct, but for Qdrant filtering we might need filename if we indexed by filename
            # In index_pdf_chunks usage above, we put 'filename' in payload. 
            # We should look up the filename if only ID is provided to ensure robust filtering if needed, 
            # OR we can add document_id to payload in qdrant too (did I? No, I put it in document_metadata dict passed to index_pdf_chunks, but index_pdf_chunks puts specific keys into payload: filename, title. It doesn't blindly copy everything.
            # Let me check my index_pdf_chunks implementation in Step 122.
            # It updates payload with `meta` (chunk['metadata']). 
            # It explicitly sets `document_filename` and `document_title`.
            # If I want to filter by document_id... I should have added it.
            # For now, I'll filter by `document_filename`.
            pass 
        query_text = request.question.strip()
        query_agent = get_query_agent()
        agent_result = query_agent.process_query(query_text, request.chat_history)
        intent = agent_result.get("intent", "document_qa")
        standalone_query = agent_result.get("standalone_query", query_text)
        
        logger.info(f"Query Agent Intent: {intent}, Standalone Query: {standalone_query}")
        
        context_chunks = []
        if intent == "document_qa":
            # 1. Embed Query
            embedder = get_embedder()
            query_vector = embedder.embed_text(standalone_query)
            
            # 2. Search Qdrant
            vector_store = QdrantVectorStore()
            
            filter_conditions = {}
            if request.filename:
                filter_conditions["document_filename"] = request.filename
            
            db_doc = None
            if request.filename:
                db_doc = crud_pdf.get_pdf_document_by_filename(db, request.filename)
            elif request.document_id:
                 doc_obj = db.query(crud_pdf.PDFDocument).filter(crud_pdf.PDFDocument.id == request.document_id).first()
                 if doc_obj:
                     db_doc = doc_obj
                     filter_conditions["document_filename"] = doc_obj.filename  # type: ignore
            
            if not filter_conditions:
                 raise HTTPException(status_code=404, detail="Document context not found")
            
            raw_results = vector_store.search(
                query_vector=query_vector,
                limit=request.top_k * 3, # Fetch more for reranking
                filter_conditions=filter_conditions
            )
            
            # Convert Qdrant results to dicts
            search_results = []
            for res in raw_results:
                 # res is dict from my `search` implementation in `qdrant_client.py` (it returns formatted_results list of dicts)
                 search_results.append({
                     "text": res["payload"].get("text", ""),
                     "similarity_score": res["score"],
                     "metadata": res["payload"],
                     "chunk_id": res["id"]
                 })
            
            if not search_results:
                logger.warning(f"No results found for PDF query: '{query_text[:50]}...'")
    
            # 3. Rerank
            reranker = Reranker()
            reranked = reranker.rerank(standalone_query, search_results, top_k=request.top_k)
            
            # 4. Optimize Context
            optimizer = ContextOptimizer()
            context_chunks = optimizer.optimize_context(reranked, standalone_query)
        else:
            logger.info(f"Skipping retrieval for PDF QA, intent: {intent}")
        
        # 5. Generate Answer
        qa_chain = get_qa_chain()
        result = qa_chain.answer_question(
            question=standalone_query,
            context_chunks=context_chunks,
            video_info={"title": request.filename}, # Mock video info for prompt compatibility
            combine_chunks=False, # They are already optimized
            context_type="pdf",
            chat_history=request.chat_history
        )
        
        process_time = (datetime.now() - start_time).total_seconds()
        
        # 6. Log to DB
        crud_pdf.create_query_log(
            db=db,
            document_id=db_doc.id if db_doc else None,  # type: ignore
            question=request.question,
            answer=result["answer"],
            confidence=result["confidence"],
            total_sources=len(result["sources"]),
            top_k=request.top_k,
            processing_time=process_time,
            sources=result["sources"]
        )
        
        return QuestionResponse(
            answer=result["answer"],
            sources=result["sources"],
            confidence=result["confidence"],
            total_sources=len(result["sources"]),
            processing_time=process_time
        )
        
    except Exception as e:
        logger.error(f"Error in ask_question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{pdf_id}")
async def delete_pdf_document(
    pdf_id: int,
    db: Session = Depends(get_db)
):
    """Delete a PDF document and all its chunks/vectors/logs"""
    try:
        # Resolve document
        doc = db.query(crud_pdf.PDFDocument).filter(crud_pdf.PDFDocument.id == pdf_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="PDF document not found")
        
        # 1. Delete points from Qdrant
        try:
            vector_store = QdrantVectorStore()
            client = vector_store._get_client()
            vector_store.ensure_collection_exists()
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            filter_condition = Filter(
                must=[
                    FieldCondition(
                        key="document_filename",
                        match=MatchValue(value=doc.filename)  # type: ignore
                    )
                ]
            )
            
            point_ids = []
            offset = None
            while True:
                res = client.scroll(
                    collection_name=vector_store.collection_name,
                    scroll_filter=filter_condition,
                    offset=offset,
                    limit=100,
                    with_payload=False,
                    with_vectors=False
                )
                points, next_offset = res
                point_ids.extend([p.id for p in points])
                if next_offset is None:
                    break
                offset = next_offset
                
            if point_ids:
                vector_store.delete_points(point_ids)
                logger.info(f"Deleted {len(point_ids)} points from Qdrant for PDF {doc.filename}")
        except Exception as q_err:
            logger.warning(f"Could not delete Qdrant points during PDF deletion: {q_err}")
            
        # 2. Delete PDF file from disk
        if doc.file_path and os.path.exists(doc.file_path):  # type: ignore
            try:
                os.remove(doc.file_path)  # type: ignore
                logger.info(f"Deleted PDF file from disk: {doc.file_path}")
            except Exception as file_err:
                logger.warning(f"Could not delete PDF file from disk: {file_err}")
                
        # 3. Delete from postgres (cascades to chunks, query_logs, summary_logs)
        crud_pdf.delete_pdf_document(db, doc.filename)  # type: ignore
        
        return {"status": "success", "message": f"Successfully deleted document {pdf_id} and all related data."}
    except Exception as e:
        logger.error(f"Error deleting PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=List[Dict])
async def list_documents(
    skip: int = 0, 
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List uploaded PDF documents"""
    docs = crud_pdf.get_all_pdf_documents(db, skip, limit)
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "title": d.title,
            "upload_date": d.upload_date,
            "total_pages": d.total_pages,
            "status": d.status
        }
        for d in docs
    ]


@router.get("/qa/history")
async def get_pdf_qa_history(
    document_id: Optional[int] = Query(None),
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Retrieve QA history for a specific PDF"""
    try:
        from app.db.models import QueryLog
        query = db.query(QueryLog)
        if document_id:
            query = query.filter(QueryLog.document_id == document_id)
        
        total_count = query.count()
        history = (
            query.order_by(QueryLog.query_date.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        
        history_list = []
        for q in history:
            history_list.append({
                "id": q.id,
                "question": q.question,
                "answer": q.answer,
                "created_at": q.query_date.isoformat() if q.query_date else None,
                "sources": q.sources or []
            })
            
        return {
            "total_count": total_count,
            "history": history_list
        }
    except Exception as e:
        logger.error(f"Error fetching PDF QA history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{pdf_id}")
async def get_pdf_document(
    pdf_id: int,
    db: Session = Depends(get_db)
):
    """Retrieve details of a specific PDF document"""
    doc = db.query(crud_pdf.PDFDocument).filter(crud_pdf.PDFDocument.id == pdf_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="PDF document not found")
    
    return {
        "id": doc.id,
        "filename": doc.filename,
        "title": doc.title,
        "upload_date": doc.upload_date,
        "uploaded_at": doc.upload_date,  # For frontend compatibility
        "total_pages": doc.total_pages,
        "status": doc.status
    }

