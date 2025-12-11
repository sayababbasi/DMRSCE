from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.postgres import get_db
from app.db.models import YouTubeVideo, User
from app.api.auth import get_current_user_dependency
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/history", tags=["history"])

class HistoryItem(BaseModel):
    id: int
    title: Optional[str] = None
    type: str # 'youtube' or 'pdf' 
    created_at: Optional[datetime] = None
    video_id: Optional[str] = None # For YouTube
    
@router.get("/recent", response_model=List[HistoryItem])
async def get_recent_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """
    Get recent processed items (YouTube videos and PDFs) for the current user.
    Ordered by most recent first.
    """
    user_id = current_user.id
    history_items = []
    
    # Fetch YouTube videos
    # We consider a video "processed" if it is indexed
    videos = db.query(YouTubeVideo).filter(
        YouTubeVideo.user_id == user_id,
        YouTubeVideo.is_indexed == True
    ).order_by(desc(YouTubeVideo.updated_at)).limit(limit).all()
    
    for video in videos:
        history_items.append({
            "id": video.id,
            "title": video.title or f"Video {video.video_id}",
            "type": "youtube",
            "created_at": video.updated_at or video.created_at,
            "video_id": video.video_id
        })
        
    # TODO: Fetch PDFs when implemented
    # pdfs = db.query(PDFDocument)....
    
    # Sort simplified list by created_at desc
    history_items.sort(key=lambda x: x["created_at"] or datetime.min, reverse=True)
    
    return history_items[:limit]
