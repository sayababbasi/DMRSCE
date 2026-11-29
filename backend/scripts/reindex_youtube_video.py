"""
Script to reindex a YouTube video into Qdrant vector database.
Can be called programmatically or run as a standalone script.

Usage:
    python -m backend.scripts.reindex_youtube_video <youtube_video_id> [--video-id <id>] [--delete-existing]
    
    OR from code:
    from backend.scripts.reindex_youtube_video import reindex_youtube_video_script
    result = reindex_youtube_video_script(youtube_video_id="abc123xyz")
"""

import sys
import pickle
from pathlib import Path
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv

env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    loaded = False
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError):
            continue

from app.db.postgres import SessionLocal
from app.db.models import YouTubeVideo, YouTubeTranscriptChunk, YouTubeTranscript
from app.ml.youtube.vector_storage import VectorStorageService
from app.ml.youtube.yt_pipeline import _extract_youtube_id
from app.ml.youtube.text_cleaner import clean_text
from app.core.config import get_settings
from app.core.utils import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _detect_language(text: str) -> Optional[str]:
    if not text:
        return None
    has_arabic = any(0x0600 <= ord(ch) <= 0x06FF for ch in text)
    if has_arabic:
        return "Urdu"
    has_devanagari = any(0x0900 <= ord(ch) <= 0x097F for ch in text)
    if has_devanagari:
        return "Hindi"
    t = text.lower()
    roman_urdu_tokens = [
        "hai","han","ho","kya","kia","ky","ka","kerna","krna","rha","raha","rahe",
        "mera","ap","tum","btao","btana","sahi","galat","kyun","kesy","kis","kislye"
    ]
    hits = sum(1 for tok in roman_urdu_tokens if tok in t)
    if hits >= 2:
        return "Roman Urdu"
    return "English"


def reindex_youtube_video_script(
    youtube_video_id: Optional[str] = None,
    video_id: Optional[int] = None,
    delete_existing: bool = False,
    db: Optional[Session] = None
) -> Dict[str, Any]:
    """
    Reindex a YouTube video into Qdrant vector database.
    
    Args:
        youtube_video_id: YouTube video ID (11 characters or URL)
        video_id: Internal database video ID
        delete_existing: If True, deletes existing indexed data before re-indexing
        db: Optional database session. If None, creates a new one.
    
    Returns:
        Dictionary with status, indexed_count, failed_count, and errors.
    """
    db_session = db
    should_close_db = False
    
    try:
        if db_session is None:
            db_session = SessionLocal()
            should_close_db = True
        
        logger.info("=" * 60)
        logger.info("YouTube Video Reindex Script")
        logger.info("=" * 60)
        
        if youtube_video_id:
            extracted_id = _extract_youtube_id(youtube_video_id)
            if extracted_id:
                youtube_video_id = extracted_id
                logger.info(f"Extracted YouTube ID: {youtube_video_id}")
            elif len(youtube_video_id) != 11:
                error_msg = f"Invalid YouTube video ID format: {youtube_video_id}"
                logger.error(error_msg)
                return {
                    "status": "error",
                    "message": error_msg,
                    "indexed_count": 0,
                    "failed_count": 0,
                    "errors": [error_msg]
                }
        
        video = None
        if video_id:
            video = db_session.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
            logger.info(f"Looking up video by ID: {video_id}")
        elif youtube_video_id:
            video = db_session.query(YouTubeVideo).filter(YouTubeVideo.video_id == youtube_video_id).first()
            logger.info(f"Looking up video by YouTube ID: {youtube_video_id}")
        
        if not video:
            error_msg = "Video not found"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "indexed_count": 0,
                "failed_count": 0,
                "errors": [error_msg]
            }
        
        logger.info(f"Found video: {video.title} (ID: {video.id}, YouTube ID: {video.video_id})")
        
        chunks = db_session.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video.id
        ).order_by(YouTubeTranscriptChunk.chunk_index).all()
        
        if not chunks:
            error_msg = "No chunks found to reindex"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "indexed_count": 0,
                "failed_count": 0,
                "errors": [error_msg]
            }
        
        logger.info(f"Found {len(chunks)} chunks to reindex")
        
        storage = VectorStorageService()
        
        if delete_existing:
            try:
                logger.info("Deleting existing indexed data...")
                storage.delete_video_chunks(video.video_id, user_id=video.user_id)
                logger.info("Deleted existing indexed data")
            except Exception as e:
                logger.warning(f"Could not delete existing data (may not exist): {str(e)}")
        
        prepared = []
        for c in chunks:
            emb = None
            if c.embedding:
                try:
                    emb = pickle.loads(c.embedding)
                except Exception:
                    emb = None
            if emb is None:
                continue
            cleaned_text = clean_text(c.text)
            prepared.append({
                "chunk_id": c.chunk_uid,
                "chunk_index": c.chunk_index,
                "text": cleaned_text,
                "start_time": c.start_time,
                "end_time": c.end_time,
                "duration": c.duration,
                "num_segments": c.num_segments,
                "text_length": len(cleaned_text) if cleaned_text is not None else c.text_length,
                "strategy": c.strategy or "hybrid",
                "avg_confidence": c.avg_confidence,
                "video_id": video.id,
                "embedding": emb,
            })
        
        logger.info(f"Prepared {len(prepared)} chunks with embeddings")
        
        if not prepared:
            error_msg = "No embeddings available to index"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "indexed_count": 0,
                "failed_count": 0,
                "errors": [error_msg]
            }
        
        transcript_language = "en"
        transcript = db_session.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video.id
        ).first()
        
        if transcript and transcript.segment_text:
            detected_lang = _detect_language(transcript.segment_text)
            if detected_lang:
                lang_map = {
                    "English": "en",
                    "Urdu": "ur",
                    "Hindi": "hi",
                    "Roman Urdu": "ur"
                }
                transcript_language = lang_map.get(detected_lang, "en")
                logger.info(f"Detected transcript language: {detected_lang} ({transcript_language})")
        
        video_metadata = {
            "youtube_video_id": video.video_id,
            "title": video.title,
            "channel_name": video.channel_name,
            "duration_seconds": video.duration_seconds,
            "video_id": video.id,
            "user_id": video.user_id,
            "transcript_language": transcript_language
        }
        
        logger.info("Starting indexing into Qdrant...")
        result = storage.index_chunks_batch(
            chunks=prepared,
            video_metadata=video_metadata,
            db=db_session,
            video_id=video.id
        )
        
        if result.get("success"):
            video.is_indexed = True
            db_session.commit()
            logger.info("Marked video as indexed in database")
        
        indexed_count = result.get("indexed_count", 0)
        failed_count = result.get("failed_count", 0)
        
        logger.info("=" * 60)
        if result.get("success"):
            logger.info(f"✅ Reindex completed successfully!")
            logger.info(f"   Indexed: {indexed_count} chunks")
            logger.info(f"   Failed: {failed_count} chunks")
        else:
            logger.warning(f"⚠️  Reindex completed with errors")
            logger.warning(f"   Indexed: {indexed_count} chunks")
            logger.warning(f"   Failed: {failed_count} chunks")
        logger.info("=" * 60)
        
        return {
            "status": "success" if result.get("success") else "failed",
            "message": f"Reindexed {indexed_count} chunks",
            "indexed_count": indexed_count,
            "failed_count": failed_count,
            "errors": result.get("errors", []),
        }
        
    except Exception as error:
        error_msg = f"Failed to reindex video: {str(error)}"
        logger.error(f"❌ {error_msg}")
        logger.exception("Full error traceback:")
        
        if db_session and should_close_db:
            db_session.rollback()
        
        return {
            "status": "error",
            "message": error_msg,
            "indexed_count": 0,
            "failed_count": 0,
            "errors": [error_msg]
        }
        
    finally:
        if db_session and should_close_db:
            db_session.close()


def main():
    """Main function for standalone script execution."""
    if len(sys.argv) < 2:
        print("\n" + "=" * 60)
        print("YouTube Video Reindex Script")
        print("=" * 60)
        print("\nUsage:")
        print("  python -m backend.scripts.reindex_youtube_video <youtube_video_id>")
        print("  python -m backend.scripts.reindex_youtube_video --video-id <database_id>")
        print("\nOptions:")
        print("  --video-id <id>        Use database video ID instead of YouTube ID")
        print("  --delete-existing      Delete existing indexed data before re-indexing")
        print("\nExamples:")
        print("  python -m backend.scripts.reindex_youtube_video dQw4w9WgXcQ")
        print("  python -m backend.scripts.reindex_youtube_video --video-id 123")
        print("  python -m backend.scripts.reindex_youtube_video dQw4w9WgXcQ --delete-existing")
        print("=" * 60 + "\n")
        sys.exit(1)
    
    youtube_video_id = None
    video_id = None
    delete_existing = False
    
    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--video-id" and i + 1 < len(sys.argv):
            video_id = int(sys.argv[i + 1])
            i += 2
        elif arg == "--delete-existing":
            delete_existing = True
            i += 1
        elif not arg.startswith("--"):
            youtube_video_id = arg
            i += 1
        else:
            i += 1
    
    if not youtube_video_id and not video_id:
        print("❌ Error: Please provide either YouTube video ID or --video-id")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("YouTube Video Reindex Script")
    print("=" * 60)
    if delete_existing:
        print("\n⚠️  WARNING: Will delete existing indexed data before re-indexing\n")
    
    result = reindex_youtube_video_script(
        youtube_video_id=youtube_video_id,
        video_id=video_id,
        delete_existing=delete_existing
    )
    
    print("\n" + "=" * 60)
    if result.get("status") == "success":
        print("✅ SUCCESS!")
        print(f"   {result.get('message', 'Video reindexed successfully')}")
        print(f"   Indexed: {result.get('indexed_count', 0)} chunks")
        print(f"   Failed: {result.get('failed_count', 0)} chunks")
    else:
        print("❌ ERROR!")
        print(f"   {result.get('message', 'Failed to reindex video')}")
        if result.get("errors"):
            for error in result.get("errors", []):
                print(f"   - {error}")
    print("=" * 60 + "\n")
    
    sys.exit(0 if result.get("status") == "success" else 1)


if __name__ == "__main__":
    main()

