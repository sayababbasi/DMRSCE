"""
Admin Dashboard API — provides comprehensive system health, model status,
service functionality, database stats, and recent activity.
Only accessible by users with is_admin=True.
"""

import os
import sys
import time
import platform
import multiprocessing
from datetime import datetime, timedelta
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, text

from app.core.config import get_settings
from app.core.utils import get_logger
from app.db.postgres import get_db
from app.db.models import (
    User, YouTubeVideo, YouTubeTranscript, YouTubeEmbedding,
    YouTubeQAHistory, YouTubeSummaryHistory,
    PDFDocument, PDFChunk, QueryLog, SummaryLog, SystemMetrics
)
from app.api.auth import get_current_user_dependency

router = APIRouter(prefix="/api/admin", tags=["admin"])
settings = get_settings()
logger = get_logger(__name__)

# Track app start time for uptime calculation
_app_start_time = time.time()


def _require_admin(current_user: User):
    """Raise 403 if the user is not an admin."""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")


# ------------------------------------------------------------------
# Helper: Database stats
# ------------------------------------------------------------------
def _get_db_stats(db: Session) -> Dict[str, Any]:
    """Gather row counts and connection status from PostgreSQL."""
    try:
        counts = {
            "users": db.query(func.count(User.id)).scalar() or 0,
            "youtube_videos": db.query(func.count(YouTubeVideo.id)).scalar() or 0,
            "youtube_transcripts": db.query(func.count(YouTubeTranscript.id)).scalar() or 0,
            "youtube_embeddings": db.query(func.count(YouTubeEmbedding.id)).scalar() or 0,
            "youtube_qa_history": db.query(func.count(YouTubeQAHistory.id)).scalar() or 0,
            "youtube_summary_history": db.query(func.count(YouTubeSummaryHistory.id)).scalar() or 0,
            "pdf_documents": db.query(func.count(PDFDocument.id)).scalar() or 0,
            "pdf_chunks": db.query(func.count(PDFChunk.id)).scalar() or 0,
            "query_logs": db.query(func.count(QueryLog.id)).scalar() or 0,
            "summary_logs": db.query(func.count(SummaryLog.id)).scalar() or 0,
        }
        return {
            "status": "connected",
            "host": settings.POSTGRES_HOST,
            "port": settings.POSTGRES_PORT,
            "database": settings.POSTGRES_DB,
            "table_counts": counts,
        }
    except Exception as e:
        logger.error(f"Database stats error: {e}")
        return {"status": "error", "error": str(e)}


# ------------------------------------------------------------------
# Helper: Qdrant stats
# ------------------------------------------------------------------
def _get_qdrant_stats() -> Dict[str, Any]:
    """Ping Qdrant and return collection info."""
    try:
        from app.db.qdrant_client import QdrantVectorStore
        qm = QdrantVectorStore()
        health = qm.health_check()
        # Try to get point counts for known collections
        collections_info = []
        try:
            client = qm._get_client()
            cols = client.get_collections()
            for col in cols.collections:
                try:
                    info = client.get_collection(col.name)
                    collections_info.append({
                        "name": col.name,
                        "points_count": info.points_count,
                        "vectors_count": info.vectors_count if hasattr(info, 'vectors_count') else None,
                        "status": str(info.status) if hasattr(info, 'status') else "unknown",
                    })
                except Exception:
                    collections_info.append({"name": col.name, "points_count": "unknown"})
        except Exception:
            pass

        return {
            "status": health.get("status", "unknown"),
            "connected": health.get("connected", False),
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
            "collections": collections_info,
            "total_collections": len(collections_info),
        }
    except Exception as e:
        logger.error(f"Qdrant stats error: {e}")
        return {"status": "error", "connected": False, "error": str(e)}


# ------------------------------------------------------------------
# Helper: AI model status
# ------------------------------------------------------------------
def _get_model_status() -> Dict[str, Any]:
    """Check which AI models are available / loaded."""
    models: Dict[str, Any] = {}

    # 1. LLM (Llama)
    try:
        llm_path = settings.LLM_MODEL_PATH
        llm_exists = False
        if llm_path:
            from pathlib import Path
            llm_exists = Path(llm_path).exists()
        else:
            # Check default location
            model_dir = settings.MODELS_DIR / "llama3"
            default_path = model_dir / settings.LLAMA_MODEL_FILE
            llm_exists = default_path.exists()
            if not llm_exists:
                # Try globbing for any gguf
                model_files = list(model_dir.glob("*.gguf"))
                if model_files:
                    default_path = model_files[0]
                    llm_exists = True
            llm_path = str(default_path) if llm_exists else str(model_dir / settings.LLAMA_MODEL_FILE)

        models["llm"] = {
            "name": "Llama 3 8B Instruct (Q4_K_M)",
            "type": settings.LLM_MODEL_TYPE,
            "model_file": settings.LLAMA_MODEL_FILE,
            "status": "available" if llm_exists else "not_found",
            "path": llm_path if llm_path else "not configured",
            "config": {
                "context_length": settings.LLM_N_CTX,
                "max_tokens": settings.LLM_MAX_TOKENS,
                "temperature": settings.LLM_TEMPERATURE,
                "threads": settings.LLM_N_THREADS,
                "gpu_layers": settings.LLM_N_GPU_LAYERS,
            },
        }
    except Exception as e:
        models["llm"] = {"name": "Llama", "status": "error", "error": str(e)}

    # 2. Whisper (Speech-to-Text)
    try:
        model_size = settings.WHISPER_MODEL_SIZE
        whisper_file = settings.MODELS_DIR / "whisper" / f"{model_size}.pt"
        whisper_exists = whisper_file.exists()

        models["whisper"] = {
            "name": f"OpenAI Whisper ({settings.WHISPER_MODEL_SIZE})",
            "status": "available" if whisper_exists else "not_found",
            "model_size": settings.WHISPER_MODEL_SIZE,
            "device": settings.WHISPER_DEVICE,
            "path": str(whisper_file) if whisper_exists else str(whisper_file),
            "config": {
                "chunk_length_seconds": settings.WHISPER_CHUNK_LENGTH_SECONDS,
                "beam_size": settings.WHISPER_BEAM_SIZE,
                "enable_chunking": settings.WHISPER_ENABLE_CHUNKING,
            },
        }
    except Exception as e:
        models["whisper"] = {"name": "Whisper", "status": "error", "error": str(e)}

    # 3. Embedding Model
    try:
        emb_path = settings.embedding_model_path
        from pathlib import Path
        emb_exists = Path(emb_path).exists() if emb_path else False

        models["embeddings"] = {
            "name": settings.embedding_model,
            "status": "available" if emb_exists else "download_on_demand",
            "path": str(emb_path),
            "vector_size": settings.VECTOR_SIZE,
        }
    except Exception as e:
        models["embeddings"] = {"name": "Embeddings", "status": "error", "error": str(e)}

    # 4. TTS (MeloTTS)
    try:
        tts_path = settings.MODELS_DIR / "tts" / "EN" / "checkpoint.pth"
        tts_exists = tts_path.exists()

        models["tts"] = {
            "name": "MeloTTS (English VCTK)",
            "status": "available" if tts_exists else "not_found",
            "path": str(tts_path) if tts_exists else "not found",
        }
    except Exception as e:
        models["tts"] = {"name": "MeloTTS", "status": "error", "error": str(e)}

    return models


# ------------------------------------------------------------------
# Helper: Service functionality status
# ------------------------------------------------------------------
def _get_services_status(db: Session) -> List[Dict[str, Any]]:
    """Determine the operational status of each major service."""
    services = []

    # 1. PDF Q&A
    try:
        pdf_count = db.query(func.count(PDFDocument.id)).scalar() or 0
        query_count = db.query(func.count(QueryLog.id)).scalar() or 0
        services.append({
            "name": "PDF Q&A",
            "description": "Upload PDFs, extract text, generate embeddings, ask questions",
            "status": "operational",
            "stats": {"documents": pdf_count, "queries": query_count},
        })
    except Exception as e:
        services.append({"name": "PDF Q&A", "status": "error", "error": str(e)})

    # 2. YouTube Processing
    try:
        video_count = db.query(func.count(YouTubeVideo.id)).scalar() or 0
        transcribed = db.query(func.count(YouTubeVideo.id)).filter(YouTubeVideo.is_transcribed == True).scalar() or 0
        indexed = db.query(func.count(YouTubeVideo.id)).filter(YouTubeVideo.is_indexed == True).scalar() or 0
        services.append({
            "name": "YouTube Processing",
            "description": "Download audio, transcribe with Whisper, index embeddings in Qdrant",
            "status": "operational",
            "stats": {"videos": video_count, "transcribed": transcribed, "indexed": indexed},
        })
    except Exception as e:
        services.append({"name": "YouTube Processing", "status": "error", "error": str(e)})

    # 3. YouTube Q&A
    try:
        qa_count = db.query(func.count(YouTubeQAHistory.id)).scalar() or 0
        services.append({
            "name": "YouTube Q&A",
            "description": "Ask questions about transcribed YouTube video content using RAG + LLM",
            "status": "operational",
            "stats": {"total_questions": qa_count},
        })
    except Exception as e:
        services.append({"name": "YouTube Q&A", "status": "error", "error": str(e)})

    # 4. Summarization
    try:
        yt_summary_count = db.query(func.count(YouTubeSummaryHistory.id)).scalar() or 0
        pdf_summary_count = db.query(func.count(SummaryLog.id)).scalar() or 0
        services.append({
            "name": "Summarization",
            "description": "Generate short / medium / detailed summaries for PDFs and YouTube videos",
            "status": "operational",
            "stats": {"youtube_summaries": yt_summary_count, "pdf_summaries": pdf_summary_count},
        })
    except Exception as e:
        services.append({"name": "Summarization", "status": "error", "error": str(e)})

    # 5. Speech (STT + TTS)
    try:
        services.append({
            "name": "Speech (STT / TTS)",
            "description": "Speech-to-Text via Whisper, Text-to-Speech via MeloTTS",
            "status": "operational",
            "stats": {},
        })
    except Exception as e:
        services.append({"name": "Speech (STT / TTS)", "status": "error", "error": str(e)})

    # 6. Authentication
    try:
        user_count = db.query(func.count(User.id)).scalar() or 0
        services.append({
            "name": "Authentication",
            "description": "JWT-based login, signup, token refresh",
            "status": "operational",
            "stats": {"total_users": user_count},
        })
    except Exception as e:
        services.append({"name": "Authentication", "status": "error", "error": str(e)})

    return services


# ------------------------------------------------------------------
# Helper: User stats
# ------------------------------------------------------------------
def _get_user_stats(db: Session) -> Dict[str, Any]:
    try:
        total = db.query(func.count(User.id)).scalar() or 0
        active = db.query(func.count(User.id)).filter(User.is_active == True).scalar() or 0
        admins = db.query(func.count(User.id)).filter(User.is_admin == True).scalar() or 0
        return {"total": total, "active": active, "admins": admins}
    except Exception as e:
        return {"error": str(e)}


# ------------------------------------------------------------------
# Helper: Content stats
# ------------------------------------------------------------------
def _get_content_stats(db: Session) -> Dict[str, Any]:
    try:
        videos = db.query(func.count(YouTubeVideo.id)).scalar() or 0
        pdfs = db.query(func.count(PDFDocument.id)).scalar() or 0
        qa_queries = (
            (db.query(func.count(YouTubeQAHistory.id)).scalar() or 0) +
            (db.query(func.count(QueryLog.id)).scalar() or 0)
        )
        summaries = (
            (db.query(func.count(YouTubeSummaryHistory.id)).scalar() or 0) +
            (db.query(func.count(SummaryLog.id)).scalar() or 0)
        )
        # Total audio hours
        total_seconds = db.query(func.sum(YouTubeVideo.duration_seconds)).scalar() or 0
        audio_hours = round(total_seconds / 3600, 2)

        return {
            "total_videos": videos,
            "total_pdfs": pdfs,
            "total_qa_queries": qa_queries,
            "total_summaries": summaries,
            "total_audio_hours": audio_hours,
        }
    except Exception as e:
        return {"error": str(e)}


# ------------------------------------------------------------------
# Helper: Recent activity
# ------------------------------------------------------------------
def _get_recent_activity(db: Session, limit: int = 10) -> Dict[str, Any]:
    try:
        # Recent YouTube QA
        recent_qa = (
            db.query(YouTubeQAHistory)
            .order_by(YouTubeQAHistory.created_at.desc())
            .limit(limit)
            .all()
        )
        qa_list = []
        for q in recent_qa:
            question_text = str(q.question) if q.question else ""
            qa_list.append({
                "id": q.id,
                "question": (question_text[:100] + "...") if len(question_text) > 100 else question_text,
                "model": q.model_name,
                "created_at": q.created_at.isoformat() if q.created_at else None,
            })

        # Recent YouTube summaries
        recent_summaries = (
            db.query(YouTubeSummaryHistory)
            .order_by(YouTubeSummaryHistory.created_at.desc())
            .limit(limit)
            .all()
        )
        summary_list = []
        for s in recent_summaries:
            summary_list.append({
                "id": s.id,
                "summary_type": s.summary_type,
                "model": s.model_name,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            })

        # Recent PDF queries
        recent_pdf_qa = (
            db.query(QueryLog)
            .order_by(QueryLog.query_date.desc())
            .limit(limit)
            .all()
        )
        pdf_qa_list = []
        for q in recent_pdf_qa:
            question_text = str(q.question) if q.question else ""
            pdf_qa_list.append({
                "id": q.id,
                "question": (question_text[:100] + "...") if len(question_text) > 100 else question_text,
                "confidence": q.confidence,
                "created_at": q.query_date.isoformat() if q.query_date else None,
            })

        return {
            "recent_youtube_qa": qa_list,
            "recent_youtube_summaries": summary_list,
            "recent_pdf_queries": pdf_qa_list,
        }
    except Exception as e:
        return {"error": str(e)}


# ------------------------------------------------------------------
# Main Endpoint
# ------------------------------------------------------------------
@router.get("/dashboard")
async def admin_dashboard(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db),
):
    """
    Comprehensive admin dashboard returning system health,
    model statuses, service functionality, and recent activity.
    """
    _require_admin(current_user)

    uptime_seconds = int(time.time() - _app_start_time)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, secs = divmod(remainder, 60)

    return {
        "system": {
            "app_name": settings.app_name,
            "version": settings.API_VERSION,
            "python_version": platform.python_version(),
            "os": f"{platform.system()} {platform.release()}",
            "cpu_count": multiprocessing.cpu_count(),
            "uptime": f"{hours}h {minutes}m {secs}s",
            "uptime_seconds": uptime_seconds,
        },
        "database": _get_db_stats(db),
        "vector_db": _get_qdrant_stats(),
        "models": _get_model_status(),
        "services": _get_services_status(db),
        "users": _get_user_stats(db),
        "content": _get_content_stats(db),
        "recent_activity": _get_recent_activity(db),
    }
