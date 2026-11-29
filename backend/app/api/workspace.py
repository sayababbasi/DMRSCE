from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime

from app.core.config import get_settings
from app.core.utils import get_logger
from app.db.postgres import get_db
from app.db.models import Workspace, PDFDocument, YouTubeVideo, ChatSession, ChatMessage, User
from app.api.auth import get_current_user_dependency
from app.ml.rag.retrieval_engine import get_rag_engine
from app.ml.llm.qa_chain import get_qa_chain

router = APIRouter(prefix="/api/workspaces", tags=["Workspaces"])
settings = get_settings()
logger = get_logger(__name__)

# Request/Response Schemas
class WorkspaceCreate(BaseModel):
    name: str
    description: Optional[str] = None

class WorkspaceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class AddDocRequest(BaseModel):
    pdf_id: Optional[int] = None
    video_id: Optional[int] = None

class AskWorkspaceRequest(BaseModel):
    question: str
    top_k: int = 5
    chat_history: Optional[List[Dict[str, str]]] = None

# Routes
@router.post("/", response_model=WorkspaceResponse)
async def create_workspace(
    payload: WorkspaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspace = Workspace(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description
    )
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    logger.info(f"Created workspace '{workspace.name}' (id: {workspace.id}) for user '{current_user.username}'")
    return workspace

@router.get("/", response_model=List[WorkspaceResponse])
async def list_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspaces = db.query(Workspace).filter(Workspace.user_id == current_user.id).all()
    return workspaces

@router.post("/{workspace_id}/documents")
async def add_document_to_workspace(
    workspace_id: int,
    payload: AddDocRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    # Verify workspace belongs to user
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.user_id == current_user.id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    if payload.pdf_id:
        pdf = db.query(PDFDocument).filter(PDFDocument.id == payload.pdf_id).first()
        if not pdf:
            raise HTTPException(status_code=404, detail="PDF Document not found")
        pdf.workspace_id = workspace_id  # type: ignore
        db.commit()
        logger.info(f"Added PDF '{pdf.filename}' to workspace '{workspace.name}'")
        return {"status": "success", "message": f"Added PDF '{pdf.filename}' to workspace"}
        
    if payload.video_id:
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == payload.video_id, YouTubeVideo.user_id == current_user.id).first()
        if not video:
            raise HTTPException(status_code=404, detail="YouTube video not found")
        video.workspace_id = workspace_id  # type: ignore
        db.commit()
        logger.info(f"Added YouTube video '{video.title}' to workspace '{workspace.name}'")
        return {"status": "success", "message": f"Added YouTube video '{video.title}' to workspace"}
        
    raise HTTPException(status_code=400, detail="Must provide pdf_id or video_id")

@router.get("/{workspace_id}/documents")
async def list_workspace_documents(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.user_id == current_user.id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    pdfs = [{
        "id": p.id,
        "type": "pdf",
        "filename": p.filename,
        "title": p.title,
        "total_pages": p.total_pages,
        "status": p.status
    } for p in workspace.pdfs]
    
    videos = [{
        "id": v.id,
        "type": "youtube",
        "youtube_video_id": v.video_id,
        "title": v.title,
        "channel_name": v.channel_name,
        "duration_seconds": v.duration_seconds
    } for v in workspace.youtube_videos]
    
    return {"pdfs": pdfs, "videos": videos}

@router.post("/{workspace_id}/ask")
async def ask_workspace(
    workspace_id: int,
    payload: AskWorkspaceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.user_id == current_user.id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    start_time = datetime.now()
    
    # Use retrieval engine
    engine = get_rag_engine()
    retrieval_res = engine.retrieve(
        query=payload.question,
        top_k=payload.top_k,
        workspace_id=workspace_id,
        use_cache=True,
        user_id=current_user.id  # type: ignore
    )
    
    context_chunks = retrieval_res.get("chunks", [])
    
    # Generate Answer
    qa_chain = get_qa_chain()
    result = qa_chain.answer_question(
        question=payload.question,
        context_chunks=context_chunks,
        video_info=None,
        combine_chunks=False, # already optimized
        context_type="pdf",
        chat_history=payload.chat_history
    )
    
    process_time = (datetime.now() - start_time).total_seconds()
    
    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "confidence": result["confidence"],
        "total_sources": len(result["sources"]),
        "processing_time": process_time,
        "retrieval_time": retrieval_res.get("retrieval_time", 0.0)
    }

# Workspaces Chat Sessions API
class ChatSessionResponse(BaseModel):
    id: str
    title: str
    workspace_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class SendMessageRequest(BaseModel):
    message: str

@router.post("/{workspace_id}/chat/session", response_model=ChatSessionResponse)
async def create_chat_session(
    workspace_id: int,
    title: Optional[str] = "New Chat Session",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.user_id == current_user.id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    session = ChatSession(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        workspace_id=workspace_id,
        title=title
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@router.get("/{workspace_id}/chat/sessions", response_model=List[ChatSessionResponse])
async def list_chat_sessions(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.user_id == current_user.id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    sessions = db.query(ChatSession).filter(ChatSession.workspace_id == workspace_id).order_by(ChatSession.created_at.desc()).all()
    return sessions

@router.get("/{workspace_id}/chat/sessions/{session_id}/messages")
async def list_session_messages(
    workspace_id: int,
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.workspace_id == workspace_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
        
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()).all()
    return [{
        "id": m.id,
        "role": m.role,
        "text": m.text,
        "citations": m.citations or [],
        "created_at": m.created_at
    } for m in messages]

@router.post("/{workspace_id}/chat/sessions/{session_id}/message")
async def send_session_message(
    workspace_id: int,
    session_id: str,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.workspace_id == workspace_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
        
    past_messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()).all()
    history = [{"role": m.role, "content": m.text} for m in past_messages]
    
    engine = get_rag_engine()
    retrieval_res = engine.retrieve(
        query=payload.message,
        top_k=5,
        workspace_id=workspace_id,
        use_cache=True,
        user_id=current_user.id  # type: ignore
    )
    context_chunks = retrieval_res.get("chunks", [])
    
    qa_chain = get_qa_chain()
    result = qa_chain.answer_question(
        question=payload.message,
        context_chunks=context_chunks,
        video_info=None,
        combine_chunks=False,
        context_type="pdf",
        chat_history=history  # type: ignore
    )
    
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        text=payload.message
    )
    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        text=result["answer"],
        citations=result["sources"]
    )
    
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    
    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "confidence": result["confidence"]
    }
