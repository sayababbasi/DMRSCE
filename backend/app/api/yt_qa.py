import json
import pickle
import numpy as np
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from typing import Optional
from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.core.config import get_settings
from app.db.postgres import get_db, engine, Base
from app.db.models import YouTubeTranscriptChunk, YouTubeEmbedding, YouTubeTranscript, YouTubeVideo
from app.ml.youtube.yt_pipeline import process_video, _extract_youtube_id
from app.ml.speech.whisper_infer import transcribe
from app.ml.youtube.transcript_chunker import chunk_transcript
from app.ml.youtube.text_cleaner import clean_chunks, clean_text
from app.ml.embeddings.embedder import generate_chunk_embeddings
from app.ml.youtube.vector_storage import VectorStorageService
from app.ml.youtube.retrieval_service import RetrievalService

settings = get_settings()
router = APIRouter(prefix="/api/youtube", tags=["youtube"])
logger = get_logger()

DATA_DIR = Path(__file__).parents[3] / "data"
YOUTUBE_DIR = DATA_DIR / "youtube"
YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)

class YouTubeRequest(BaseModel):
    url: HttpUrl
    force: Optional[bool] = False


class YouTubeQueryRequest(BaseModel):
    query: str
    youtube_video_id: Optional[str] = None
    video_id: Optional[int] = None
    top_k: int = 10
    similarity_threshold: Optional[float] = None
    min_confidence: Optional[float] = None


@router.post("/process")
async def process_youtube_video(
    payload: YouTubeRequest,
    db: Session = Depends(get_db)
):
    try:
        youtube_id = _extract_youtube_id(str(payload.url))
        if youtube_id:
            existing_video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_id
            ).first()
            
            if existing_video and existing_video.is_transcribed and existing_video.total_chunks > 0 and not (getattr(payload, "force", False)):
                chunks_count = db.query(YouTubeTranscriptChunk).filter(
                    YouTubeTranscriptChunk.video_id == existing_video.id
                ).count()
                
                if chunks_count > 0:
                    logger.info(f"Video {youtube_id} already fully processed, returning data from DB")
                    
                    transcripts = db.query(YouTubeTranscript).filter(
                        YouTubeTranscript.video_id == existing_video.id
                    ).order_by(YouTubeTranscript.segment_index).all()
                    
                    db_chunks = db.query(YouTubeTranscriptChunk).filter(
                        YouTubeTranscriptChunk.video_id == existing_video.id
                    ).order_by(YouTubeTranscriptChunk.chunk_index).all()
                    
                    chunks_data = []
                    for chunk in db_chunks[:5]:
                        cleaned_text = clean_text(chunk.text)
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
                    
                    full_text = clean_text(" ".join([t.segment_text for t in transcripts]))
                    detected_language = "en"
                    
                    return {
                        "video_id": existing_video.id,
                        "youtube_video_id": existing_video.video_id,
                        "status": "success",
                        "from_cache": True,
                        "message": "Video already processed, returning data from database",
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
                        }
                    }
        
        output_dir = YOUTUBE_DIR / "temp"
        
        result = process_video(
            url=str(payload.url),
            output_dir=output_dir,
            db=db
        )

        video_record = result.get("video_record")
        if not video_record:
            raise RuntimeError("Failed to save video to database")

        video_metadata = {
            "title": video_record.title,
            "duration_seconds": video_record.duration_seconds,
            "channel_name": video_record.channel_name,
            "video_id": video_record.video_id
        }

        wav_audio_path = Path(result.get("wav_audio"))
        transcription_result = transcribe(
            audio_path=wav_audio_path,
            db=db,
            video_id=video_record.id,
            video_metadata=video_metadata
        )

        segments = transcription_result.get("segments", [])
        detected_language = transcription_result.get("language", "en")
        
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
        
        # Clean transcript segments and update in database (reclean functionality)
        logger.info(f"Cleaning {len(db_transcripts)} transcript segments...")
        cleaned_segments = []
        transcripts_updated = 0
        for t in db_transcripts:
            text = t.segment_text or ""
            cleaned = clean_text(text)
            if cleaned != text:
                t.segment_text = cleaned
                t.segment_length = len(cleaned)
                transcripts_updated += 1
            seg = {
                "id": t.segment_index,
                "start": float(t.start_time or 0.0),
                "end": float(t.end_time or 0.0),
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
        
        logger.info(f"Generating embeddings for {len(cleaned_chunks)} chunks")
        def progress_callback(current: int, total: int):
            if current % 10 == 0 or current == total:
                logger.info(f"Embedding progress: {current}/{total} chunks processed")
        
        chunks_with_embeddings = generate_chunk_embeddings(
            chunks=cleaned_chunks,
            batch_size=32,
            progress_callback=progress_callback,
            memory_efficient=True
        )
        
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
        
        # Build cleaned full_text from cleaned segments
        cleaned_full_text = clean_text(" ".join([t.segment_text for t in transcripts]), language=detected_language)
        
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
                        existing_embedding.qdrant_point_id = qdrant_point_id
                        existing_embedding.embedding_model = embedding_model
                        existing_embedding.embedding_dimension = embedding_dimension
                        existing_embedding.similarity_score = None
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
                youtube_video_id=video_record.video_id
            )
            
            if is_duplicate:
                logger.info(f"Video {video_record.video_id} already indexed in Qdrant, skipping indexing")
            else:
                video_metadata = {
                    "youtube_video_id": video_record.video_id,
                    "title": video_record.title,
                    "channel_name": video_record.channel_name,
                    "duration_seconds": video_record.duration_seconds,
                    "video_id": video_record.id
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


@router.post("/query")
async def query_youtube_video(
    payload: YouTubeQueryRequest,
    db: Session = Depends(get_db)
):
    try:
        if not payload.query or not payload.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        query_text = payload.query.strip()
        logger.info(f"Processing query: '{query_text[:50]}...'")
        
        youtube_video_id = payload.youtube_video_id if payload.youtube_video_id and payload.youtube_video_id != "string" else None
        video_id = payload.video_id if payload.video_id and payload.video_id > 0 else None
        
        if youtube_video_id:
            extracted_id = _extract_youtube_id(youtube_video_id)
            if extracted_id:
                youtube_video_id = extracted_id
                logger.info(f"Extracted YouTube video ID '{extracted_id}' from URL: {payload.youtube_video_id[:50]}...")
            elif len(youtube_video_id) != 11:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid YouTube video ID format. Expected 11 characters or valid YouTube URL, got: {youtube_video_id[:50]}"
                )
        
        if youtube_video_id:
            logger.info(f"Filtering by YouTube video ID: {youtube_video_id}")
        if video_id:
            logger.info(f"Filtering by video ID: {video_id}")
        
        if payload.similarity_threshold is not None:
            if payload.similarity_threshold == 0:
                similarity_threshold = None
                logger.info("Similarity threshold set to 0, searching without threshold (returning all matches)")
            elif payload.similarity_threshold > 0:
                similarity_threshold = payload.similarity_threshold
                logger.info(f"Using custom similarity threshold: {similarity_threshold}")
            else:
                similarity_threshold = None
                logger.warning(f"Invalid similarity threshold {payload.similarity_threshold}, using no threshold")
        else:
            similarity_threshold = settings.SIMILARITY_THRESHOLD
            logger.info(f"Using default similarity threshold: {similarity_threshold}")
        
        retrieval_service = RetrievalService(
            similarity_threshold=similarity_threshold,
            default_top_k=payload.top_k
        )
        
        try:
            results = retrieval_service.search(
                query=query_text,
                top_k=payload.top_k,
                similarity_threshold=similarity_threshold,
                video_id=video_id,
                youtube_video_id=youtube_video_id,
                min_confidence=payload.min_confidence
            )
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}") from e
        finally:
            retrieval_service.close()
        
        enhanced_results = []
        for result in results:
            video_id = result.get("video_id")
            youtube_video_id = result.get("youtube_video_id")
            video_info = None
            if video_id:
                video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
                if video:
                    video_info = {
                        "video_id": video.id,
                        "youtube_video_id": video.video_id,
                        "title": video.title,
                        "channel_name": video.channel_name,
                        "duration_seconds": video.duration_seconds,
                        "video_url": video.video_url
                    }
            elif youtube_video_id:
                video = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == youtube_video_id).first()
                if video:
                    video_info = {
                        "video_id": video.id,
                        "youtube_video_id": video.video_id,
                        "title": video.title,
                        "channel_name": video.channel_name,
                        "duration_seconds": video.duration_seconds,
                        "video_url": video.video_url
                    }
            
            enhanced_result = result.copy()
            if video_info:
                enhanced_result["video_info"] = video_info
            
            enhanced_results.append(enhanced_result)
        
        return {
            "status": "success",
            "query": payload.query,
            "results_count": len(enhanced_results),
            "results": enhanced_results
        }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Query failed")
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/video/{video_id}")
async def get_youtube_video_info(
    video_id: int,
    db: Session = Depends(get_db)
):
    try:
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        chunks_count = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video.id
        ).count()
        
        segments_count = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video.id
        ).count()
        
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
                "total_segments": segments_count,
                "total_chunks": chunks_count,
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
        
        return await get_youtube_video_info(video.id, db)
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Failed to get video info")
        raise HTTPException(status_code=500, detail=str(error)) from error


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
