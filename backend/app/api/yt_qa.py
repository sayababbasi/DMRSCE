import json
import pickle
import numpy as np
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any, Callable, List

from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.core.config import get_settings
from app.db.postgres import get_db, engine, Base, SessionLocal
from app.db.models import (
    YouTubeTranscriptChunk, YouTubeEmbedding, YouTubeTranscript, YouTubeVideo,
    YouTubeQAHistory, YouTubeSummaryHistory, User
)
from app.ml.youtube.yt_pipeline import process_video, _extract_youtube_id
from app.ml.speech.whisper_infer import transcribe
from app.ml.youtube.transcript_chunker import chunk_transcript
from app.ml.youtube.text_cleaner import clean_chunks, clean_text
from app.ml.embeddings.embedder import generate_chunk_embeddings
from app.ml.youtube.vector_storage import VectorStorageService
from app.ml.youtube.retrieval_service import RetrievalService
from app.ml.rag.retrieval_engine import get_rag_engine
from app.ml.llm.qa_chain import get_qa_chain
from app.ml.llm.summarization_engine import get_summarization_engine
from app.api.auth import get_current_user_dependency
from app.ml.llm.query_agent import get_query_agent



settings = get_settings()
router = APIRouter(prefix="/api/youtube", tags=["youtube"])
logger = get_logger()




_transcription_executor: Optional[ThreadPoolExecutor] = None


def _get_transcription_executor() -> ThreadPoolExecutor:
    """Get or create the transcription thread pool executor"""
    global _transcription_executor
    if _transcription_executor is None:

        _transcription_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transcription")
        logger.info("Created transcription thread pool executor with 1 worker")
    return _transcription_executor


def _shutdown_transcription_executor():
    """Shutdown the transcription thread pool executor gracefully"""
    global _transcription_executor
    if _transcription_executor is not None:
        logger.info("Shutting down transcription thread pool executor...")
        _transcription_executor.shutdown(wait=True, cancel_futures=True)
        _transcription_executor = None
        logger.info("Transcription thread pool executor shutdown complete")


async def _transcribe_with_timeout(
    audio_path: Path,
    video_id: int,
    video_metadata: Dict[str, Any],
    timeout_seconds: Optional[int] = None
) -> Dict[str, Any]:
    """
    Run transcription in a thread pool executor with timeout to prevent blocking the async event loop.
    Creates a new database session in the thread for thread safety.
    """
    if timeout_seconds is None:
        timeout_seconds = settings.WHISPER_TRANSCRIPTION_TIMEOUT
    
    logger.info(f"Starting transcription with timeout of {timeout_seconds}s for: {audio_path.name}")
    
    def _run_transcription():
        """Synchronous transcription function to run in thread pool with its own DB session"""
        db = SessionLocal()
        try:
            logger.info(f"Created new DB session in transcription thread for video ID: {video_id}")

            import os
            import multiprocessing
            cpu_count = multiprocessing.cpu_count()
            num_threads = min(cpu_count, 6)
            os.environ['OMP_NUM_THREADS'] = str(num_threads)
            os.environ['MKL_NUM_THREADS'] = str(num_threads)
            logger.info(f"Set OMP/MKL threads to {num_threads} in transcription thread")
            
            result = transcribe(
                audio_path=audio_path,
                db=db,
                video_id=video_id,
                video_metadata=video_metadata
            )
            db.commit()
            logger.info(f"Transcription completed successfully in thread for video ID: {video_id}")
            return result
        except Exception as e:
            logger.error(f"Transcription error in thread: {str(e)}", exc_info=True)
            db.rollback()
            raise
        finally:
            db.close()
            logger.info(f"Closed DB session in transcription thread")
    
    try:
        # Run transcription in thread pool with timeout
        executor = _get_transcription_executor()
        loop = asyncio.get_event_loop()
        result = await asyncio.wait_for(
            loop.run_in_executor(executor, _run_transcription),
            timeout=timeout_seconds
        )
        logger.info(f"Transcription completed successfully for: {audio_path.name}")
        return result
    except asyncio.TimeoutError:
        error_msg = f"Transcription timed out after {timeout_seconds}s for: {audio_path.name}"
        logger.error(error_msg)
        raise HTTPException(
            status_code=504,
            detail=f"Transcription timed out. The audio file may be too long or the process is stuck. Please try again or contact support."
        )
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        error_msg = f"Transcription failed: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(e)}"
        )


def _detect_language(text: str) -> Optional[str]:
    if not text:
        return None
    has_arabic = any(
        (0x0600 <= ord(ch) <= 0x06FF) or (0x0750 <= ord(ch) <= 0x077F) or (0xFB50 <= ord(ch) <= 0xFDFF) or (0xFE70 <= ord(ch) <= 0xFEFF)
        for ch in text
    )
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
DATA_DIR = Path(__file__).parents[3] / "data"
YOUTUBE_DIR = DATA_DIR / "youtube"
YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)

class YouTubeRequest(BaseModel):
    url: HttpUrl
    force: Optional[bool] = False


class YouTubeQARequest(BaseModel):
    query: str
    youtube_video_id: Optional[str] = None
    video_id: Optional[int] = None
    top_k: int = 5
    similarity_threshold: Optional[float] = None
    use_llm: bool = True
    temperature: Optional[float] = None
    include_sources: bool = True
    user_id: Optional[int] = None  
    save_history: bool = True  
    chat_history: Optional[List[Dict[str, str]]] = None


class YouTubeSummarizeRequest(BaseModel):
    youtube_video_id: Optional[str] = None
    video_id: Optional[int] = None
    summary_type: str = "medium" 
    use_sections: bool = False
    user_id: Optional[int] = None  
    save_history: bool = True  
    force: Optional[bool] = False  

@router.post("/process")
async def process_youtube_video(
    payload: YouTubeRequest,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        user_id = current_user.id
        youtube_id = _extract_youtube_id(str(payload.url))
        if youtube_id:
            existing_video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_id,
                YouTubeVideo.user_id == user_id
            ).first()
            
            if existing_video and existing_video.is_transcribed and existing_video.total_chunks > 0 and not (getattr(payload, "force", False)):
                if existing_video.total_chunks > 0:
                    logger.info(f"Video {youtube_id} already fully processed, returning data from DB")
                    
                    transcripts = db.query(YouTubeTranscript).filter(
                        YouTubeTranscript.video_id == existing_video.id
                    ).order_by(YouTubeTranscript.segment_index).all()
                    
                    db_chunks = db.query(YouTubeTranscriptChunk).filter(
                        YouTubeTranscriptChunk.video_id == existing_video.id
                    ).order_by(YouTubeTranscriptChunk.chunk_index).all()
                    
                    chunks_data = []
                    for chunk in db_chunks[:5]:
                        cleaned_text = clean_text(chunk.text)  # type: ignore
                        chunk_dict = {
                            "chunk_id": chunk.chunk_uid,
                            "chunk_index": chunk.chunk_index,
                            "text": cleaned_text,
                            "start_time": chunk.start_time,
                            "end_time": chunk.end_time,
                            "duration": chunk.duration,
                            "num_segments": chunk.num_segments,
                            "text_length": len(cleaned_text) if cleaned_text is not None else chunk.text_length,
                            "strategy": chunk.strategy or "hybrid",
                        }
                        chunks_data.append(chunk_dict)
                    
                    full_text = clean_text(" ".join([t.segment_text for t in transcripts]))  # type: ignore
                    detected_language = "en"
                    
                    return {
                        "video_id": existing_video.id,
                        "youtube_video_id": existing_video.video_id,
                        "title": existing_video.title,
                        "status": "success",
                        "from_cache": True,
                        "message": "This video is already processed and ready to use!",
                        "transcription": {
                            "full_text": full_text,
                            "segments_count": len(transcripts),
                            "language": detected_language,
                            "language_probability": None,
                            "timestamp_alignment": {"is_valid": True}
                        },
                        "chunking": {
                            "chunks_count": len(db_chunks),
                            "strategy": existing_video.chunk_strategy or "hybrid",
                            "embedding_dimension": db_chunks[0].embedding_dimension if db_chunks and db_chunks[0].embedding_dimension else 384,
                            "chunks": chunks_data
                        },
                        "total_chunks": len(db_chunks)
                    }
        
        output_dir = YOUTUBE_DIR / "temp"
        
        result = process_video(
            url=str(payload.url),
            output_dir=output_dir,
            db=db,
            user_id=user_id  # type: ignore
        )

        video_record = result.get("video_record")
        if not video_record:
            raise RuntimeError("Failed to save video to database")

        video_metadata = {
            "title": video_record.title,
            "duration_seconds": video_record.duration_seconds,
            "channel_name": video_record.channel_name,
            "video_id": video_record.video_id,
            "user_id": user_id  # Include user_id for per-user indexing
        }

        wav_audio_path = Path(result.get("wav_audio"))  # type: ignore
        
        # Run transcription in thread pool with timeout to prevent blocking
        # Note: We don't pass the db session - a new one will be created in the thread
        logger.info(f"Starting non-blocking transcription for video ID: {video_record.id}")
        transcription_result = await _transcribe_with_timeout(
            audio_path=wav_audio_path,
            video_id=video_record.id,
            video_metadata=video_metadata,
            timeout_seconds=settings.WHISPER_TRANSCRIPTION_TIMEOUT
        )
        
        # Refresh the video record to get updated transcription status from database
        db.refresh(video_record)

        segments = transcription_result.get("segments", [])
        detected_language = transcription_result.get("language", "en")
        
        # Unload Whisper model to free memory before loading embedding model
        logger.info("Unloading Whisper model to free memory...")
        try:
            from app.ml.speech.whisper_infer import clear_model_cache
            clear_model_cache()
            logger.info("Whisper model cache cleared")
        except Exception as e:
            logger.warning(f"Could not clear Whisper model cache: {e}")
        
        # Aggressive memory cleanup
        logger.info("Performing aggressive memory cleanup...")
        import gc
        import torch
        
        # Clear PyTorch cache if available
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.info("CUDA cache cleared")
        
        # Force Python garbage collection multiple times
        for i in range(3):
            collected = gc.collect()
            if collected > 0:
                logger.info(f"GC pass {i+1}: Collected {collected} objects")
        
        # Brief wait to ensure memory is fully released
        import time
        time.sleep(0.5)
        logger.info("Memory cleanup complete")
        
        db_transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_record.id
        ).order_by(YouTubeTranscript.segment_index).all()
        saved_segments_count = len(db_transcripts)
        
        original_segments_count = len(segments)
        if original_segments_count != saved_segments_count:
            logger.info(
                f"Segment filtering: {original_segments_count} segments generated, "
                f"{saved_segments_count} valid segments saved to database "
                f"({original_segments_count - saved_segments_count} invalid segments filtered)"
            )
        
        logger.info(f"Cleaning {len(db_transcripts)} transcript segments...")
        cleaned_segments = []
        transcripts_updated = 0
        for t in db_transcripts:
            text = t.segment_text or ""
            cleaned = clean_text(text)  # type: ignore
            if cleaned != text:
                t.segment_text = cleaned  # type: ignore
                t.segment_length = len(cleaned)  # type: ignore
                transcripts_updated += 1
            seg = {
                "id": t.segment_index,
                "start": float(t.start_time or 0.0),  # type: ignore
                "end": float(t.end_time or 0.0),  # type: ignore
                "text": cleaned,
                "confidence": t.confidence_score,
            }
            cleaned_segments.append(seg)
        
        if transcripts_updated > 0:
            db.commit()
            logger.info(f"Updated {transcripts_updated} transcript segments with cleaned text")
        
        chunks = chunk_transcript(
            segments=cleaned_segments,
            video_id=video_record.id,
            strategy="hybrid"
        )
        
        logger.info(f"Cleaning {len(chunks)} chunks (language: {detected_language})")
        cleaned_chunks = clean_chunks(chunks, language=detected_language)
        
        # Clean up memory before loading embedding model
        logger.info("Cleaning up memory before generating embeddings...")
        import gc
        gc.collect()
        
        logger.info(f"Generating embeddings for {len(cleaned_chunks)} chunks")
        def progress_callback(current: int, total: int):
            if current % 10 == 0 or current == total:
                logger.info(f"Embedding progress: {current}/{total} chunks processed")
        
        try:
            chunks_with_embeddings = generate_chunk_embeddings(
                chunks=cleaned_chunks,
                batch_size=16,  # Reduced batch size for memory efficiency
                progress_callback=progress_callback,
                memory_efficient=True
            )
        except OSError as mem_error:
            if "paging file" in str(mem_error).lower() or "1455" in str(mem_error):
                logger.error("Out of memory error. Trying with smaller batch size...")
                # Retry with even smaller batch size
                gc.collect()
                chunks_with_embeddings = generate_chunk_embeddings(
                    chunks=cleaned_chunks,
                    batch_size=8,  # Very small batch size
                    progress_callback=progress_callback,
                    memory_efficient=True
                )
            else:
                raise
        
        try:
            from sqlalchemy import inspect, text
            inspector = inspect(engine)
            columns = [col['name'] for col in inspector.get_columns('youtube_transcript_chunks')]
            
            if 'embedding' not in columns:
                logger.info("Adding embedding columns to youtube_transcript_chunks table...")
                with engine.connect() as conn:
                    try:
                        conn.execute(text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding BYTEA"))
                        conn.execute(text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding_model VARCHAR(200)"))
                        conn.execute(text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding_dimension INTEGER"))
                        conn.commit()
                        logger.info("Embedding columns added successfully")
                    except Exception as e:
                        if "already exists" not in str(e).lower() and "duplicate" not in str(e).lower():
                            logger.warning(f"Could not add embedding columns: {e}")
                        else:
                            logger.info("Embedding columns already exist")
        except Exception as e:
            logger.warning(f"Could not check/add embedding columns: {e}")
            Base.metadata.create_all(bind=engine, tables=[YouTubeTranscriptChunk.__table__])
        
        db.query(YouTubeTranscriptChunk).filter(YouTubeTranscriptChunk.video_id == video_record.id).delete()

        embedding_dimension = 384
        embedding_model = settings.embedding_model
        if chunks_with_embeddings:
            embedding_dimension = chunks_with_embeddings[0].get("embedding_dimension", 384)

        saved_count = 0
        error_count = 0
        
        for chunk in chunks_with_embeddings:
            embedding_array = chunk.get("embedding")
            embedding_bytes = None
            
            if embedding_array is not None:
                try:
                    if isinstance(embedding_array, np.ndarray):
                        embedding_bytes = pickle.dumps(embedding_array)
                    else:
                        embedding_bytes = pickle.dumps(np.array(embedding_array))
                except Exception as e:
                    logger.warning(f"Failed to serialize embedding for chunk {chunk.get('chunk_index')}: {e}")
            
            try:
                chunk_record = YouTubeTranscriptChunk(
                    video_id=video_record.id,
                    chunk_uid=chunk["chunk_id"],
                    chunk_index=chunk["chunk_index"],
                    strategy=chunk.get("strategy", "hybrid"),
                    chunk_priority=chunk.get("chunk_priority"),
                    text=chunk["text"],
                    text_length=chunk["text_length"],
                    start_time=chunk["start_time"],
                    end_time=chunk["end_time"],
                    duration=chunk["duration"],
                    num_segments=chunk["num_segments"],
                    avg_confidence=chunk.get("avg_confidence"),
                    segment_indices=json.dumps(chunk.get("segment_indices", [])),
                    embedding=embedding_bytes,
                    embedding_model=embedding_model,
                    embedding_dimension=embedding_dimension,
                )
                db.add(chunk_record)
                saved_count += 1
            except Exception as e:
                error_count += 1
                logger.error(f"Failed to save chunk {chunk.get('chunk_index')} with embedding: {e}")
                try:
                    chunk_record = YouTubeTranscriptChunk(
                        video_id=video_record.id,
                        chunk_uid=chunk["chunk_id"],
                        chunk_index=chunk["chunk_index"],
                        strategy=chunk.get("strategy", "hybrid"),
                        chunk_priority=chunk.get("chunk_priority"),
                        text=chunk["text"],
                        text_length=chunk["text_length"],
                        start_time=chunk["start_time"],
                        end_time=chunk["end_time"],
                        duration=chunk["duration"],
                        num_segments=chunk["num_segments"],
                        avg_confidence=chunk.get("avg_confidence"),
                        segment_indices=json.dumps(chunk.get("segment_indices", [])),
                    )
                    db.add(chunk_record)
                    saved_count += 1
                    logger.info(f"Saved chunk without embedding (columns may not exist yet)")
                except Exception as e2:
                    logger.error(f"Failed to save chunk even without embedding: {e2}")

        video_record.total_chunks = saved_count
        video_record.chunk_strategy = "hybrid"
        db.commit()
        db.refresh(video_record)
        
        if error_count > 0:
            logger.warning(f"Saved {saved_count}/{len(chunks_with_embeddings)} chunks ({error_count} errors)")
        else:
            logger.info(f"Saved {saved_count} chunks with embeddings (dimension: {embedding_dimension})")
        
        logger.info("Saving embeddings to YouTubeEmbedding table...")
        embedding_saved_count = 0
        embedding_error_count = 0
        
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_record.id
        ).order_by(YouTubeTranscript.segment_index).all()
        
        cleaned_full_text = clean_text(" ".join([t.segment_text for t in transcripts]), language=detected_language)  # type: ignore
        
        transcript_map = {t.segment_index: t for t in transcripts}
        processed_transcript_ids = set()
        
        for chunk in chunks_with_embeddings:
            embedding_array = chunk.get("embedding")
            if embedding_array is None:
                continue
            
            segment_indices = chunk.get("segment_indices", [])
            if not segment_indices:
                chunk_start = chunk.get("start_time", 0)
                chunk_end = chunk.get("end_time", 0)
                segment_indices = [
                    t.segment_index for t in transcripts
                    if t.start_time >= chunk_start and t.end_time <= chunk_end
                ]
            
            for seg_idx in segment_indices[:1]:
                if seg_idx not in transcript_map:
                    continue
                
                transcript = transcript_map[seg_idx]
                if transcript.id in processed_transcript_ids:
                    continue
                
                existing_embedding = db.query(YouTubeEmbedding).filter(
                    YouTubeEmbedding.transcript_id == transcript.id
                ).first()
                
                if existing_embedding:
                    try:
                        qdrant_point_id = f"video_{video_record.id}_transcript_{transcript.id}"
                        existing_embedding.qdrant_point_id = qdrant_point_id  # type: ignore
                        existing_embedding.embedding_model = embedding_model  # type: ignore
                        existing_embedding.embedding_dimension = embedding_dimension  # type: ignore
                        existing_embedding.similarity_score = None  # type: ignore
                        embedding_saved_count += 1
                        processed_transcript_ids.add(transcript.id)
                    except Exception as e:
                        embedding_error_count += 1
                        logger.warning(f"Failed to update embedding for transcript {transcript.id}: {e}")
                else:
                    try:
                        qdrant_point_id = f"video_{video_record.id}_transcript_{transcript.id}"
                        embedding_record = YouTubeEmbedding(
                            video_id=video_record.id,
                            transcript_id=transcript.id,
                            qdrant_point_id=qdrant_point_id,
                            qdrant_collection="youtube_transcripts",
                            embedding_model=embedding_model,
                            embedding_dimension=embedding_dimension,
                            similarity_score=None,
                        )
                        db.add(embedding_record)
                        embedding_saved_count += 1
                        processed_transcript_ids.add(transcript.id)
                    except Exception as e:
                        embedding_error_count += 1
                        logger.warning(f"Failed to save embedding for transcript {transcript.id}: {e}")
        
        db.commit()
        
        if embedding_saved_count > 0:
            logger.info(f"Saved {embedding_saved_count} embeddings to YouTubeEmbedding table")
        if embedding_error_count > 0:
            logger.warning(f"Failed to save {embedding_error_count} embeddings to YouTubeEmbedding table")

        logger.info("Indexing chunks in Qdrant vector database...")
        qdrant_indexed = False
        qdrant_indexed_count = 0
        try:
            storage_service = VectorStorageService()
            
            is_duplicate, existing_video_id = storage_service.check_duplicate_video(
                db=db,
                video_id=video_record.id,
                youtube_video_id=video_record.video_id,
                user_id=user_id  # Check duplicate per user  # type: ignore
            )
            
            if is_duplicate:
                logger.info(f"Video {video_record.video_id} already indexed in Qdrant, skipping indexing")
            else:
                transcript_language = transcription_result.get("language", "en")
                lang_map = {
                    "English": "en",
                    "Urdu": "ur",
                    "Hindi": "hi",
                    "Roman Urdu": "Roman Urdu"
                }
                transcript_lang_code = lang_map.get(transcript_language, "en")
                
                video_metadata = {
                    "youtube_video_id": video_record.video_id,
                    "title": video_record.title,
                    "channel_name": video_record.channel_name,
                    "duration_seconds": video_record.duration_seconds,
                    "video_id": video_record.id,
                    "user_id": user_id,
                    "transcript_language": transcript_lang_code
                }
                
                index_result = storage_service.index_chunks_batch(
                    chunks=chunks_with_embeddings,
                    video_metadata=video_metadata,
                    db=db,
                    video_id=video_record.id
                )
                
                qdrant_indexed = index_result.get("success", False)
                qdrant_indexed_count = index_result.get("indexed_count", 0)
                
                if qdrant_indexed:
                    video_record.is_indexed = True
                    db.commit()
                    logger.info(f"Successfully indexed {qdrant_indexed_count} chunks in Qdrant")
                else:
                    logger.warning(f"Failed to index chunks in Qdrant: {index_result.get('errors', [])}")
                
                storage_service.close()
        except Exception as e:
            logger.error(f"Error indexing chunks in Qdrant: {str(e)}")
            qdrant_indexed = False
            qdrant_indexed_count = 0

        return {
            "video_id": video_record.id,
            "youtube_video_id": video_record.video_id,
            "status": "success",
            "from_cache": False,
            "raw_audio": result.get("raw_audio"),
            "wav_audio": result.get("wav_audio"),
            "transcription": {
                "full_text": cleaned_full_text,
                "segments_count": saved_segments_count,
                "original_segments_count": original_segments_count,
                "language": transcription_result.get("language"),
                "language_probability": transcription_result.get("language_probability"),
                "timestamp_alignment": transcription_result.get("metadata", {}).get("timestamp_alignment", {})
            },
            "chunking": {
                "chunks_count": len(chunks_with_embeddings),
                "strategy": "hybrid",
                "embedding_dimension": embedding_dimension,
                "chunks": [
                    {
                        k: v for k, v in chunk.items() 
                        if k != "embedding"  # Remove numpy array embedding from response
                    }
                    for chunk in (chunks_with_embeddings[:5] if len(chunks_with_embeddings) > 5 else chunks_with_embeddings)
                ]
            },
            "qdrant_indexing": {
                "indexed": qdrant_indexed,
                "indexed_count": qdrant_indexed_count,
                "collection": settings.YOUTUBE_COLLECTION_NAME,
                "use_memory": settings.QDRANT_USE_MEMORY
            },
            "message": "Video processed, transcribed, chunked, and saved to database successfully"
        }
    except ValueError as error:
        logger.error("Invalid URL: %s", str(error))
        raise HTTPException(status_code=400, detail=f"Invalid YouTube URL: {str(error)}") from error
    except Exception as error:
        logger.exception("Processing failed")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.post("/qa")
async def answer_youtube_question(
    payload: YouTubeQARequest,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        if not payload.query or not payload.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        query_text = payload.query.strip()
        logger.info(f"Processing QA query: '{query_text[:50]}...'")
        
        # Phase 2: Pre-Retrieval Agent
        query_agent = get_query_agent()
        agent_result = query_agent.process_query(query_text, payload.chat_history)
        intent = agent_result.get("intent", "document_qa")
        standalone_query = agent_result.get("standalone_query", query_text)
        
        logger.info(f"Query Agent Intent: {intent}, Standalone Query: {standalone_query}")
        
        user_id = payload.user_id
        if not user_id:
            user_id = current_user.id
            logger.info(f"Auto-detected user_id: {user_id} from token")
        elif not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to query on behalf of this user")
        
        youtube_video_id = payload.youtube_video_id if payload.youtube_video_id and payload.youtube_video_id != "string" else None
        video_id = payload.video_id if payload.video_id and payload.video_id > 0 else None
        
        if youtube_video_id:
            extracted_id = _extract_youtube_id(youtube_video_id)
            if extracted_id:
                youtube_video_id = extracted_id
            elif len(youtube_video_id) != 11:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid YouTube video ID format. Expected 11 characters or valid YouTube URL, got: {youtube_video_id[:50]}"
                )
        
        video_info = None
        video = None
        video_query = db.query(YouTubeVideo).filter(YouTubeVideo.user_id == user_id)
        if video_id:
            video = video_query.filter(YouTubeVideo.id == video_id).first()
        elif youtube_video_id:
            video = video_query.filter(YouTubeVideo.video_id == youtube_video_id).first()

        if video:
            transcript_language = None
            transcript = db.query(YouTubeTranscript).filter(
                YouTubeTranscript.video_id == video.id
            ).first()
            
            if transcript and transcript.segment_text:
                detected_lang = _detect_language(transcript.segment_text)  # type: ignore
                if detected_lang:
                    lang_map = {
                        "English": "en",
                        "Urdu": "ur",
                        "Hindi": "hi",
                        "Roman Urdu": "Roman Urdu"
                    }
                    transcript_language = lang_map.get(detected_lang, "en")
            
            video_info = {
                "video_id": video.id,
                "youtube_video_id": video.video_id,
                "title": video.title,
                "channel_name": video.channel_name,
                "duration_seconds": video.duration_seconds,
                "video_url": video.video_url,
                "transcript_language": transcript_language or "en"
            }
            video_id = video.id

            # Auto-healing: If video is marked as indexed but Qdrant has 0 points (e.g. after a DB switch/reset),
            # recreate the points in Qdrant using the saved database embeddings.
            if video.is_indexed:
                try:
                    from app.db.qdrant_client import QdrantVectorStore
                    from qdrant_client.models import Filter, FieldCondition, MatchValue
                    import pickle
                    import numpy as np
                    from datetime import datetime, timezone
                    
                    store = QdrantVectorStore()
                    client = store._get_client()
                    
                    # Ensure collection exists
                    store.ensure_collection_exists()
                    
                    # Check if points exist for this video for this specific user
                    search_filter = Filter(
                        must=[
                            FieldCondition(
                                key="video_id",
                                match=MatchValue(value=video.id)  # type: ignore
                            ),
                            FieldCondition(
                                key="user_id",
                                match=MatchValue(value=user_id)  # type: ignore
                            )
                        ]
                    )
                    
                    count_res = client.count(
                        collection_name=store.collection_name,
                        count_filter=search_filter,
                        exact=True
                    )
                    
                    if count_res.count == 0:
                        logger.warning(f"Video {video.video_id} is marked as indexed for user {user_id}, but Qdrant has 0 points. Performing auto-reindexing...")
                        
                        chunks = db.query(YouTubeTranscriptChunk).filter(
                            YouTubeTranscriptChunk.video_id == video.id
                        ).order_by(YouTubeTranscriptChunk.chunk_index).all()
                        
                        if chunks:
                            points = []
                            for chunk in chunks:
                                if chunk.embedding:
                                    try:
                                        embedding_array = pickle.loads(chunk.embedding)  # type: ignore
                                        if isinstance(embedding_array, np.ndarray):
                                            vector = embedding_array.tolist()
                                        else:
                                            vector = list(embedding_array)
                                            
                                        payload_data = {
                                            "video_id": video.id,
                                            "youtube_video_id": video.video_id,
                                            "user_id": int(user_id),  # type: ignore
                                            "chunk_id": chunk.chunk_uid,
                                            "chunk_index": chunk.chunk_index,
                                            "text": chunk.text,
                                            "start_time": chunk.start_time,
                                            "end_time": chunk.end_time,
                                            "duration": chunk.duration,
                                            "timestamp": chunk.start_time,
                                            "num_segments": chunk.num_segments,
                                            "text_length": len(chunk.text) if chunk.text else chunk.text_length,  # type: ignore
                                            "strategy": chunk.strategy or "hybrid",
                                            "avg_confidence": chunk.avg_confidence,
                                            "video_title": video.title,
                                            "channel_name": video.channel_name,
                                            "transcript_language": transcript_language or "en",
                                            "created_at": datetime.now(timezone.utc).isoformat()
                                        }
                                        
                                        from qdrant_client.models import PointStruct
                                        points.append(
                                            PointStruct(
                                                id=chunk.chunk_uid,  # type: ignore
                                                vector=vector,
                                                payload=payload_data
                                            )
                                        )
                                    except Exception as chunk_e:
                                        logger.error(f"Error loading embedding for chunk {chunk.chunk_index}: {chunk_e}")
                            
                            if points:
                                client.upsert(
                                    collection_name=store.collection_name,
                                    points=points
                                )
                                logger.info(f"Auto-reindexed {len(points)} chunks into Qdrant for video {video.video_id} (user_id: {user_id})")
                except Exception as e:
                    logger.error(f"Failed to perform auto-reindexing check: {e}")
        
        if not video_info:
            raise HTTPException(
                status_code=404,
                detail="Video not found. Please process the video first using POST /api/youtube/process"
            )
        
        similarity_threshold = payload.similarity_threshold if payload.similarity_threshold is not None else settings.SIMILARITY_THRESHOLD
        
        results = []
        if intent == "document_qa":
            try:
                rag_engine = get_rag_engine(
                    similarity_threshold=similarity_threshold,
                    default_top_k=payload.top_k,
                    rerank_top_k=payload.top_k,
                    use_query_expansion=True,
                    use_reranking=True,
                    use_diversity=True
                )
                
                transcript_lang = video_info.get("transcript_language", "en") if video_info else None
                retrieval_result = rag_engine.retrieve(
                    query=standalone_query,
                    top_k=payload.top_k,
                    video_id=video_id,  # type: ignore
                    youtube_video_id=youtube_video_id,
                    similarity_threshold=similarity_threshold,
                    max_context_tokens=settings.LLM_MAX_CONTEXT_TOKENS,
                    use_cache=True,
                    user_id=user_id,  # type: ignore
                    transcript_language=transcript_lang  # type: ignore
                )
                
                results = retrieval_result.get("chunks", [])
                logger.info(
                    f"RAG retrieval: {retrieval_result['chunks_used']}/{retrieval_result['total_chunks_retrieved']} "
                    f"chunks used (time: {retrieval_result['retrieval_time']:.3f}s)"
                )
                
            except Exception as e:
                error_str = str(e)
                is_corruption_error = (
                    "OutputTooSmall" in error_str or
                    "panicked" in error_str.lower() or
                    "task.*panicked" in error_str.lower() or
                    "collection" in error_str.lower() and ("corrupt" in error_str.lower() or "not found" in error_str.lower())
                )
                
                if is_corruption_error:
                    logger.error(f"Qdrant collection corruption detected: {error_str[:200]}")
                    logger.warning("Collection is corrupted. User needs to re-index videos.")
                    return {
                        "status": "success",
                        "query": query_text,
                        "answer": "The video database is corrupted and needs to be re-indexed. Please use the 'Re-index' option for this video to fix the issue and enable question-answering.",
                        "sources": [],
                        "confidence": 0.0,
                        "results_count": 0,
                        "error": "collection_corrupted",
                        "similarity_threshold_used": similarity_threshold
                    }
                
                if "collection" in error_str.lower() or "not found" in error_str.lower():
                    logger.error(f"Qdrant collection issue detected: {error_str[:200]}")
                    logger.info("Collection may be empty or not indexed. User needs to re-index videos.")
                    return {
                        "status": "success",
                        "query": query_text,
                        "answer": "The video database needs to be indexed. Please use the 'Re-index' option for this video to enable question-answering.",
                        "sources": [],
                        "confidence": 0.0,
                        "results_count": 0,
                        "error": "collection_not_indexed",
                        "similarity_threshold_used": similarity_threshold
                    }
                
                logger.error(f"RAG retrieval failed: {error_str}, falling back to basic retrieval")
                from app.ml.youtube.retrieval_service import RetrievalService
                retrieval_service = RetrievalService(
                    similarity_threshold=similarity_threshold,
                    default_top_k=payload.top_k
                )
                try:
                    transcript_lang = video_info.get("transcript_language", "en") if video_info else None
                    results = retrieval_service.search(
                        query=standalone_query,
                        top_k=payload.top_k,
                        similarity_threshold=similarity_threshold,
                        video_id=video_id,  # type: ignore
                        youtube_video_id=youtube_video_id,
                        user_id=user_id,  # type: ignore
                        transcript_language=transcript_lang  # type: ignore
                    )
                except Exception as fallback_error:
                    logger.error(f"Fallback retrieval also failed: {str(fallback_error)}")
                    return {
                        "status": "success",
                        "query": query_text,
                        "answer": "Unable to search the video database. Please ensure the video has been processed and indexed. You may need to use the 'Re-index' option.",
                        "sources": [],
                        "confidence": 0.0,
                        "results_count": 0,
                        "error": "retrieval_failed",
                        "similarity_threshold_used": similarity_threshold
                    }
                finally:
                    retrieval_service.close()
        else:
            logger.info(f"Skipping retrieval for intent: {intent}")
            results = []
        
        if not results:
            logger.warning(f"No results found for query: '{query_text[:50]}...'")

        
        filtered_results = [
            r for r in results 
            if r.get("similarity_score", 0.0) >= similarity_threshold
        ]
        
        if not filtered_results:
            logger.warning(
                f"Found {len(results)} results but none meet similarity threshold {similarity_threshold}. "
                f"Highest score: {max([r.get('similarity_score', 0.0) for r in results]) if results else 0.0:.3f}"
            )

        
        results = filtered_results
        logger.info(
            f"Using {len(results)} results that meet similarity threshold {similarity_threshold} "
            f"(filtered from {len(results) + len([r for r in results if r.get('similarity_score', 0.0) < similarity_threshold])} total)"
        )

        # We removed query_processor from this file to avoid conflicts.
        # Fallback to English if we can't detect it since it's just for translation.
        transcript_lang = video_info.get("transcript_language", "en") if video_info else "en"
        user_query_lang = _detect_language(query_text) or "English"

        if payload.use_llm:
            try:
                limited_results = results[:min(5, len(results))] if results else []
                
                qa_chain = get_qa_chain(temperature=payload.temperature)
                preferred_language = _detect_language(query_text)
                
                
                qa_result = qa_chain.answer_question(
                    question=standalone_query,
                    context_chunks=limited_results,
                    video_info=video_info,
                    combine_chunks=True,
                    include_sources=payload.include_sources,
                    preferred_language=preferred_language,
                    chat_history=payload.chat_history
                )
                
                answer_text = qa_result.get("answer", "")
                answer_text = qa_result.get("answer", "")
                if user_query_lang != "English" and answer_text:
                    logger.info("Translation skipped. Please implement standalone translation if needed.")
                    qa_result["answer"] = answer_text
                
                qa_history_id = None
                if payload.save_history and user_id and user_id > 0:
                    try:
                        user = db.query(User).filter(User.id == user_id).first()
                        if user:
                            qa_history = YouTubeQAHistory(
                                user_id=user_id,
                                video_id=video_id,
                                question=query_text,
                                answer=answer_text,
                                confidence=qa_result.get("confidence", 0.0),
                                sources=qa_result.get("sources", []),
                                model_name=qa_result.get("model", "llama-3.1-8b-instruct"),
                                tokens_used=qa_result.get("tokens_used", 0),
                                chunks_used=qa_result.get("chunks_used", len(results))
                            )
                            db.add(qa_history)
                            db.commit()
                            db.refresh(qa_history)
                            qa_history_id = qa_history.id
                            logger.info(f"QA history saved with ID: {qa_history_id}")
                    except Exception as e:
                        logger.warning(f"Failed to save QA history: {str(e)}")
                        db.rollback()
                
                formatted_sources = []
                for source in qa_result.get("sources", []):
                    timestamp = source.get("timestamp", "")
                    text_preview = source.get("text_preview", source.get("text", ""))
                    video_title = source.get("video_title", video_info.get("title", "") if video_info else "")
                    
                    reference_parts = []
                    if timestamp:
                        reference_parts.append(timestamp)
                    if text_preview:
                        reference_parts.append(f": {text_preview}")
                    
                    formatted_sources.append({
                        "type": "youtube",
                        "reference": " ".join(reference_parts) if reference_parts else timestamp,
                        "text": text_preview,
                        "timestamp": timestamp,
                        "video_title": video_title
                    })
                
                return {
                    "status": "success",
                    "query": query_text,
                    "answer": answer_text,
                    "sources": formatted_sources,
                    "confidence": qa_result.get("confidence", 0.0),
                    "tokens_used": qa_result.get("tokens_used", 0),
                    "chunks_used": qa_result.get("chunks_used", len(results)),
                    "model": qa_result.get("model", "llama-3.1-8b-instruct"),
                    "results_count": len(results),
                    "qa_history_id": qa_history_id,
                    "retrieved_chunks": results if not payload.include_sources else None,
                    "translation_used": query_info.get("translation_used", False)
                }
            except Exception as e:
                logger.error(f"LLM QA generation failed: {str(e)}")
                return {
                    "status": "partial",
                    "query": query_text,
                    "answer": f"LLM generation failed: {str(e)}. Here are the retrieved chunks:",
                    "sources": [
                        {
                            "timestamp": f"{r.get('start_time', 0):.0f}s - {r.get('end_time', 0):.0f}s",
                            "text_preview": r.get("text", "")[:200]
                        }
                        for r in results[:5]
                    ],
                    "confidence": 0.0,
                    "error": str(e),
                    "results_count": len(results),
                    "retrieved_chunks": results
                }
        else:
            return {
                "status": "success",
                "query": query_text,
                "answer": "LLM generation disabled. Retrieved chunks provided.",
                "sources": [
                    {
                        "timestamp": f"{r.get('start_time', 0):.0f}s - {r.get('end_time', 0):.0f}s",
                        "text_preview": r.get("text", "")[:200],
                        "similarity_score": r.get("similarity_score", 0.0)
                    }
                    for r in results
                ],
                "confidence": results[0].get("similarity_score", 0.0) if results else 0.0,
                "results_count": len(results),
                "retrieved_chunks": results
            }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("QA failed")
        raise HTTPException(status_code=500, detail=str(error)) from error



@router.post("/summarize")
async def summarize_youtube_video(
    payload: YouTubeSummarizeRequest,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        user_id = payload.user_id
        if not user_id:
            user_id = current_user.id
            logger.info(f"Auto-detected user_id: {user_id} from token")
        elif not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to summarize for this user")
        
        youtube_video_id = payload.youtube_video_id if payload.youtube_video_id and payload.youtube_video_id != "string" else None
        video_id = payload.video_id if payload.video_id and payload.video_id > 0 else None
        
        if youtube_video_id:
            extracted_id = _extract_youtube_id(youtube_video_id)
            if extracted_id:
                youtube_video_id = extracted_id
            elif len(youtube_video_id) != 11:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid YouTube video ID format. Expected 11 characters or valid YouTube URL"
                )
        
        video = None
        video_query = db.query(YouTubeVideo).filter(YouTubeVideo.user_id == user_id)
        if video_id:
            video = video_query.filter(YouTubeVideo.id == video_id).first()
        elif youtube_video_id:
            video = video_query.filter(YouTubeVideo.video_id == youtube_video_id).first()
        
        if not video:
            raise HTTPException(
                status_code=404,
                detail="Video not found. Please process the video first using POST /api/youtube/process"
            )
        
        if not video.is_transcribed:
            raise HTTPException(
                status_code=400,
                detail="Video has not been transcribed yet. Please process the video first."
            )
        
        existing_summary = None
        if user_id and user_id > 0:
            existing_summary = db.query(YouTubeSummaryHistory).filter(
                YouTubeSummaryHistory.user_id == user_id,
                YouTubeSummaryHistory.video_id == video.id,
                YouTubeSummaryHistory.summary_type == payload.summary_type,
                YouTubeSummaryHistory.use_sections == payload.use_sections
            ).order_by(YouTubeSummaryHistory.created_at.desc()).first()
        
        if existing_summary and not payload.force:
            logger.info(f"Returning existing summary (ID: {existing_summary.id}) for video {video.id}, user {user_id}")
            return {
                "status": "success",
                "video_id": video.id,
                "youtube_video_id": video.video_id,
                "video_title": video.title,
                "summary_history_id": existing_summary.id,
                "summary": existing_summary.summary,
                "summary_type": existing_summary.summary_type,
                "key_points": existing_summary.key_points or [],
                "key_points_count": existing_summary.key_points_count or 0,
                "sections": existing_summary.sections if existing_summary.use_sections else None,
                "model": existing_summary.model_name or "llama-3.1-8b-instruct",
                "tokens_used": existing_summary.tokens_used or 0,
                "from_cache": True
            }

        import time
        start_time = time.time()
        
        video_info = {
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "title": video.title,
            "channel_name": video.channel_name,
            "duration_seconds": video.duration_seconds,
            "video_url": video.video_url
        }

        summarization_engine = get_summarization_engine()
        
        chunks = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video.id
        ).order_by(YouTubeTranscriptChunk.chunk_index).all()
        
        result = {}
        if not chunks:
            transcripts = db.query(YouTubeTranscript).filter(
                YouTubeTranscript.video_id == video.id
            ).order_by(YouTubeTranscript.segment_index).all()
            
            if not transcripts:
                raise HTTPException(status_code=400, detail="No transcript found for video")
            
            transcript_text = clean_text(" ".join([t.segment_text for t in transcripts]))
            
            if not transcript_text or len(transcript_text.strip()) < 50:
                raise HTTPException(status_code=400, detail="Transcript too short for video")
            
            result = summarization_engine.summarize_transcript(
                transcript_text=transcript_text,
                summary_type=payload.summary_type,
                video_info=video_info
            )
        else:
            truncation_ratios = {
                "short": 0.4,
                "medium": 0.8,
                "detailed": 1.0
            }
            
            ratio = truncation_ratios.get(payload.summary_type, 0.7)
            num_chunks_to_use = max(1, int(len(chunks) * ratio))
            
            if payload.summary_type == "short" and len(chunks) > 5:
                first_count = max(1, int(len(chunks) * 0.3))
                last_count = max(1, int(len(chunks) * 0.1))
                selected_chunks = chunks[:first_count] + chunks[-last_count:]
            else:
                selected_chunks = chunks[:num_chunks_to_use]
            
            logger.info(
                f"Using {len(selected_chunks)}/{len(chunks)} chunks for {payload.summary_type} summary "
                f"(ratio: {ratio:.0%})"
            )
            
            if payload.use_sections:
                sections = [
                    {
                        "text": clean_text(chunk.text),
                        "start_time": chunk.start_time,
                        "end_time": chunk.end_time,
                        "chunk_index": chunk.chunk_index
                    }
                    for chunk in selected_chunks[:20]
                ]
                
                if sections:
                    result = summarization_engine.summarize_by_sections(
                        sections=sections,
                        video_info=video_info
                    )
                else:
                    transcript_text = clean_text(" ".join([chunk.text for chunk in selected_chunks]))
                    result = summarization_engine.summarize_transcript(
                        transcript_text=transcript_text,
                        summary_type=payload.summary_type,
                        video_info=video_info
                    )
            else:
                transcript_text = clean_text(" ".join([chunk.text for chunk in selected_chunks]))
                
                if not transcript_text or len(transcript_text.strip()) < 50:
                    raise HTTPException(status_code=400, detail="Transcript too short for video")
                
                max_lengths = {
                    "short": 2000,
                    "medium": 6000,
                    "detailed": None
                }
                max_length = max_lengths.get(payload.summary_type, 5000)
                
                result = summarization_engine.summarize_transcript(
                    transcript_text=transcript_text,
                    summary_type=payload.summary_type,
                    video_info=video_info,
                    max_length=max_length
                )
        
        processing_time = time.time() - start_time
        processing_time_seconds = round(processing_time, 2)
        
        summary_text = result.get("summary", "").strip()
        has_error = result.get("error") is not None or not summary_text or result.get("tokens_used", 0) == 0
        
        if has_error:
            error_msg = result.get("error", "Summary generation failed")
            raise HTTPException(status_code=500, detail=error_msg)
        
        logger.info(
            f"Summary generation completed in {processing_time_seconds}s "
            f"(type: {payload.summary_type}, tokens: {result.get('tokens_used', 0)})"
        )
        
        summary_history_id = None
        if payload.save_history and user_id and user_id > 0 and summary_text:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    existing_rec = db.query(YouTubeSummaryHistory).filter(
                        YouTubeSummaryHistory.user_id == user_id,
                        YouTubeSummaryHistory.video_id == video.id,
                        YouTubeSummaryHistory.summary_type == payload.summary_type,
                        YouTubeSummaryHistory.use_sections == payload.use_sections
                    ).first()
                    
                    if existing_rec:
                        existing_rec.summary = summary_text
                        existing_rec.key_points = result.get("key_points", [])
                        existing_rec.key_points_count = len(result.get("key_points", []))
                        existing_rec.sections = result.get("sections", []) if payload.use_sections else None
                        existing_rec.model_name = result.get("model", "llama-3.1-8b-instruct")
                        existing_rec.tokens_used = result.get("tokens_used", 0)
                        summary_history_id = existing_rec.id
                    else:
                        summary_history = YouTubeSummaryHistory(
                            user_id=user_id,
                            video_id=video.id,
                            summary=summary_text,
                            summary_type=payload.summary_type,
                            key_points=result.get("key_points", []),
                            key_points_count=len(result.get("key_points", [])),
                            sections=result.get("sections", []) if payload.use_sections else None,
                            use_sections=payload.use_sections,
                            model_name=result.get("model", "llama-3.1-8b-instruct"),
                            tokens_used=result.get("tokens_used", 0)
                        )
                        db.add(summary_history)
                        db.commit()
                        summary_history_id = summary_history.id
            except Exception as e:
                logger.warning(f"Failed to save summary history: {str(e)}")
                db.rollback()

        return {
            "status": "success",
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "video_title": video.title,
            "summary_history_id": summary_history_id,
            "summary": summary_text,
            "summary_type": payload.summary_type,
            "key_points": result.get("key_points", []),
            "key_points_count": len(result.get("key_points", [])),
            "sections": result.get("sections", []) if payload.use_sections else None,
            "model": result.get("model", "llama-3.1-8b-instruct"),
            "tokens_used": result.get("tokens_used", 0),
            "from_cache": False,
            "processing_time_seconds": processing_time_seconds
        }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Summarization failed")
        raise HTTPException(status_code=500, detail=str(error)) from error



@router.get("/video/{video_id}")
async def get_youtube_video_info(
    video_id: int,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        if video.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied. You don't have permission to access this video.")
        
        return {
            "status": "success",
            "video": {
                "id": video.id,
                "youtube_video_id": video.video_id,
                "title": video.title,
                "description": video.description,
                "channel_name": video.channel_name,
                "channel_id": video.channel_id,
                "duration_seconds": video.duration_seconds,
                "view_count": video.view_count,
                "like_count": video.like_count,
                "published_at": video.published_at.isoformat() if video.published_at else None,
                "video_url": video.video_url,
                "is_downloaded": video.is_downloaded,
                "is_transcribed": video.is_transcribed,
                "is_indexed": video.is_indexed,
                "total_segments": video.total_segments or 0,
                "total_chunks": video.total_chunks or 0,
                "chunk_strategy": video.chunk_strategy,
                "transcription_model": video.transcription_model,
                "transcription_accuracy": video.transcription_accuracy,
                "created_at": video.created_at.isoformat() if video.created_at else None,
                "transcribed_at": video.transcribed_at.isoformat() if video.transcribed_at else None
            }
        }
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Failed to get video info")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/video/youtube/{youtube_video_id:path}")
async def get_youtube_video_info_by_youtube_id(
    youtube_video_id: str,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        from urllib.parse import unquote
        decoded_id = unquote(youtube_video_id)
        
        extracted_id = _extract_youtube_id(decoded_id)
        
        if extracted_id:
            video_id_to_search = extracted_id
            logger.info(f"Extracted video ID '{extracted_id}' from URL: {decoded_id[:50]}...")
        else:
            if len(decoded_id) == 11:
                video_id_to_search = decoded_id
                logger.info(f"Using provided video ID: {video_id_to_search}")
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Could not extract valid YouTube video ID from: {decoded_id}. Please provide a valid YouTube URL or 11-character video ID."
                )
        
        if len(video_id_to_search) != 11:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid YouTube video ID format. Expected 11 characters, got {len(video_id_to_search)}: {video_id_to_search}"
            )
        
        video = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == video_id_to_search).first()
        
        if not video:
            raise HTTPException(
                status_code=404, 
                detail=f"Video not found. Video ID: {video_id_to_search}. Please process the video first using POST /api/youtube/process"
            )
        
        if video.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied. You don't have permission to access this video.")
        
        return {
            "status": "success",
            "video": {
                "id": video.id,
                "youtube_video_id": video.video_id,
                "title": video.title,
                "description": video.description,
                "channel_name": video.channel_name,
                "channel_id": video.channel_id,
                "duration_seconds": video.duration_seconds,
                "view_count": video.view_count,
                "like_count": video.like_count,
                "published_at": video.published_at.isoformat() if video.published_at else None,
                "video_url": video.video_url,
                "is_downloaded": video.is_downloaded,
                "is_transcribed": video.is_transcribed,
                "is_indexed": video.is_indexed,
                "total_segments": video.total_segments or 0,
                "total_chunks": video.total_chunks or 0,
                "chunk_strategy": video.chunk_strategy,
                "transcription_model": video.transcription_model,
                "transcription_accuracy": video.transcription_accuracy,
                "created_at": video.created_at.isoformat() if video.created_at else None,
                "transcribed_at": video.transcribed_at.isoformat() if video.transcribed_at else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Failed to get video info")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/transcript/{youtube_video_id:path}")
async def get_youtube_transcript(
    youtube_video_id: str,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        
        from urllib.parse import unquote
        decoded_id = unquote(youtube_video_id)
        extracted_id = _extract_youtube_id(decoded_id)
        
        if extracted_id:
            video_id_to_search = extracted_id
        else:
            if len(decoded_id) == 11:
                video_id_to_search = decoded_id
            else:
                raise HTTPException(status_code=400, detail="Invalid YouTube video ID")
        
        video = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == video_id_to_search).first()
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        if video.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video.id
        ).order_by(YouTubeTranscript.segment_index).all()
        
        if not transcripts:
            raise HTTPException(status_code=404, detail="Transcript not found for this video")
        
        segments = []
        full_text_parts = []
        
        for transcript in transcripts:
            segment = {
                "id": transcript.id,
                "segment_index": transcript.segment_index,
                "segment_text": transcript.segment_text,
                "start_time": transcript.start_time,
                "end_time": transcript.end_time,
                "confidence": transcript.confidence_score,
            }
            segments.append(segment)
            full_text_parts.append(transcript.segment_text)
        
        full_text = " ".join(full_text_parts)  # type: ignore
        
        return {
            "status": "success",
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "video_title": video.title,
            "segments": segments,
            "full_text": full_text,
            "total_segments": len(segments),
        }
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Failed to get transcript")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/collection/health")
async def check_qdrant_collection_health(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        
        from app.db.qdrant_client import QdrantVectorStore
        from app.core.config import get_settings
        
        settings = get_settings()
        vector_store = QdrantVectorStore(use_memory=settings.QDRANT_USE_MEMORY)
        
        health_status = vector_store.check_collection_health()
        
        if health_status.get("corruption_detected"):
            return {
                "status": "corrupted",
                "healthy": False,
                "corruption_detected": True,
                "message": "Collection corruption detected. Use script: python -m backend.scripts.reindex_youtube_video to fix.",
                "details": health_status
            }
        
        return {
            "status": "healthy" if health_status.get("healthy") else "unhealthy",
            "healthy": health_status.get("healthy", False),
            "corruption_detected": health_status.get("corruption_detected", False),
            "details": health_status
        }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Failed to check collection health")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/videos")
async def list_youtube_videos(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0
):
    try:
        
        videos = db.query(YouTubeVideo).filter(
            YouTubeVideo.user_id == current_user.id
        ).order_by(YouTubeVideo.created_at.desc()).offset(offset).limit(limit).all()
        
        video_list = []
        for video in videos:
            video_list.append({
                "id": video.id,
                "video_id": video.video_id,
                "title": video.title,
                "description": video.description,
                "channel_name": video.channel_name,
                "channel_id": video.channel_id,
                "duration_seconds": video.duration_seconds,
                "view_count": video.view_count,
                "like_count": video.like_count,
                "published_at": video.published_at.isoformat() if video.published_at else None,
                "video_url": video.video_url,
                "is_downloaded": video.is_downloaded,
                "is_transcribed": video.is_transcribed,
                "is_indexed": video.is_indexed,
                "total_segments": video.total_segments or 0,
                "total_chunks": video.total_chunks or 0,
                "chunk_strategy": video.chunk_strategy,
                "transcription_model": video.transcription_model,
                "transcription_accuracy": video.transcription_accuracy,
                "created_at": video.created_at.isoformat() if video.created_at else None,
                "transcribed_at": video.transcribed_at.isoformat() if video.transcribed_at else None,
                "uploaded_at": video.created_at.isoformat() if video.created_at else None,
            })
        
        return video_list
        
    except Exception as error:
        logger.exception("Failed to list videos")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/qa/history")
async def get_qa_history(
    current_user: User = Depends(get_current_user_dependency),
    user_id: Optional[int] = None,
    video_id: Optional[int] = None,
    youtube_video_id: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    try:
        if user_id is None:
            user_id = current_user.id  # type: ignore
        elif not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this history")

        query = db.query(YouTubeQAHistory).filter(YouTubeQAHistory.user_id == user_id)

        if youtube_video_id:
            extracted = _extract_youtube_id(youtube_video_id)
            if extracted:
                youtube_video_id = extracted

        if video_id:
            video = db.query(YouTubeVideo).filter(
                YouTubeVideo.id == video_id,
                YouTubeVideo.user_id == user_id
            ).first()
            if not video:
                return {
                    "status": "success",
                    "count": 0,
                    "total_count": 0,
                    "limit": limit,
                    "offset": offset,
                    "has_more": False,
                    "history": []
                }
            query = query.filter(YouTubeQAHistory.video_id == video_id)
        elif youtube_video_id:
            video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_video_id,
                YouTubeVideo.user_id == user_id
            ).first()
            if not video:
                return {
                    "status": "success",
                    "count": 0,
                    "total_count": 0,
                    "limit": limit,
                    "offset": offset,
                    "has_more": False,
                    "history": []
                }
            query = query.filter(YouTubeQAHistory.video_id == video.id)

        total_count = query.count()

        history = query.order_by(YouTubeQAHistory.created_at.desc()).offset(offset).limit(limit).all()

        return {
            "status": "success",
            "count": len(history),
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + limit) < total_count,
            "history": [
                {
                    "id": h.id,
                    "question": h.question,
                    "answer": h.answer,
                    "confidence": h.confidence,
                    "sources": h.sources,
                    "model_name": h.model_name,
                    "tokens_used": h.tokens_used,
                    "video_id": h.video_id,
                    "created_at": h.created_at.isoformat() if h.created_at else None
                }
                for h in history
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get QA history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/summarize/history")
async def get_summary_history(
    current_user: User = Depends(get_current_user_dependency),
    user_id: Optional[int] = None,
    video_id: Optional[int] = None,
    youtube_video_id: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    try:
        if not user_id:
            user_id = current_user.id  # type: ignore
        elif not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this history")
        
        query = db.query(YouTubeSummaryHistory).filter(YouTubeSummaryHistory.user_id == user_id)
        
        if video_id:
            query = query.filter(YouTubeSummaryHistory.video_id == video_id)
        elif youtube_video_id:
            video = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == youtube_video_id).first()
            if video:
                query = query.filter(YouTubeSummaryHistory.video_id == video.id)
        
        history = query.order_by(YouTubeSummaryHistory.created_at.desc()).limit(limit).all()
        
        return {
            "status": "success",
            "count": len(history),
            "history": [
                {
                    "id": h.id,
                    "summary": h.summary,
                    "summary_type": h.summary_type,
                    "key_points": h.key_points,
                    "key_points_count": h.key_points_count,
                    "model_name": h.model_name,
                    "tokens_used": h.tokens_used,
                    "video_id": h.video_id,
                    "use_sections": h.use_sections,
                    "created_at": h.created_at.isoformat() if h.created_at else None
                }
                for h in history
            ]
        }
    except Exception as e:
        logger.error(f"Failed to get summary history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/summary")
async def get_saved_summary(
    current_user: User = Depends(get_current_user_dependency),
    youtube_video_id: Optional[str] = None,
    video_id: Optional[int] = None,
    summary_type: str = "medium",
    use_sections: bool = False,
    db: Session = Depends(get_db)
):
    try:
        
        video_query = db.query(YouTubeVideo).filter(YouTubeVideo.user_id == current_user.id)
        video = None
        
        if video_id:
            video = video_query.filter(YouTubeVideo.id == video_id).first()
        elif youtube_video_id:
            extracted = _extract_youtube_id(youtube_video_id)
            if extracted:
                youtube_video_id = extracted
            video = video_query.filter(YouTubeVideo.video_id == youtube_video_id).first()
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found for this user")
        
        summary = db.query(YouTubeSummaryHistory).filter(
            YouTubeSummaryHistory.user_id == current_user.id,
            YouTubeSummaryHistory.video_id == video.id,
            YouTubeSummaryHistory.summary_type == summary_type,
            YouTubeSummaryHistory.use_sections == use_sections
        ).order_by(YouTubeSummaryHistory.created_at.desc()).first()
        
        if not summary:
            raise HTTPException(
                status_code=404,
                detail="No saved summary found for this video and summary type"
            )
        
        return {
            "status": "success",
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "video_title": video.title,
            "summary_history_id": summary.id,
            "summary": summary.summary,
            "summary_type": summary.summary_type,
            "key_points": summary.key_points or [],
            "key_points_count": summary.key_points_count or 0,
            "sections": summary.sections if summary.use_sections else None,
            "model": summary.model_name or "llama-3.1-8b-instruct",
            "tokens_used": summary.tokens_used or 0,
            "use_sections": summary.use_sections,
            "from_cache": True
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to fetch saved summary")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/health")
async def youtube_health_check():
    try:
        from app.db.qdrant_client import QdrantVectorStore
        
        qdrant_store = QdrantVectorStore()
        health = qdrant_store.health_check()
        
        return {
            "status": "healthy",
            "module": "youtube",
            "qdrant": health
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "module": "youtube",
            "error": str(e)
        }