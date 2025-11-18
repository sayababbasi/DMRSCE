import json
import pickle
import numpy as np
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.core.config import get_settings
from app.db.postgres import get_db, engine, Base
from app.db.models import YouTubeTranscriptChunk, YouTubeEmbedding, YouTubeTranscript
from app.ml.youtube.yt_pipeline import process_video
from app.ml.speech.whisper_infer import transcribe
from app.ml.youtube.transcript_chunker import chunk_transcript
from app.ml.youtube.text_cleaner import clean_chunks
from app.ml.embeddings.embedder import generate_chunk_embeddings

settings = get_settings()
router = APIRouter(prefix="/api/youtube", tags=["youtube"])
logger = get_logger()

DATA_DIR = Path(__file__).parents[3] / "data"
YOUTUBE_DIR = DATA_DIR / "youtube"
YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)

class YouTubeRequest(BaseModel):
    url: HttpUrl

@router.post("/process")
async def process_youtube_video(
    payload: YouTubeRequest,
    db: Session = Depends(get_db)
):
    # Process YouTube video: download, transcribe, generate embeddings
    try:
        output_dir = YOUTUBE_DIR / "temp"
        
        result = process_video(
            url=str(payload.url),
            output_dir=output_dir,
            db=db
        )

        video_record = result.get("video_record")
        if not video_record:
            raise RuntimeError("Failed to save video to database")

        # Prepare video metadata for transcription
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
        
        chunks = chunk_transcript(
            segments=segments,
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
        
        # Save embeddings to YouTubeEmbedding table for each transcript segment
        # This creates the proper relationship between transcripts and embeddings
        logger.info("Saving embeddings to YouTubeEmbedding table...")
        embedding_saved_count = 0
        embedding_error_count = 0
        
        # Get all transcripts for this video
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_record.id
        ).order_by(YouTubeTranscript.segment_index).all()
        
        # Create a mapping of segment_index to transcript
        transcript_map = {t.segment_index: t for t in transcripts}
        
        # Save embeddings for chunks that correspond to transcript segments
        for chunk in chunks_with_embeddings:
            embedding_array = chunk.get("embedding")
            if embedding_array is None:
                continue
            
            # Get segment indices for this chunk
            segment_indices = chunk.get("segment_indices", [])
            if not segment_indices:
                # If no segment indices, try to match by time range
                chunk_start = chunk.get("start_time", 0)
                chunk_end = chunk.get("end_time", 0)
                segment_indices = [
                    t.segment_index for t in transcripts
                    if t.start_time >= chunk_start and t.end_time <= chunk_end
                ]
            
            # Save embedding for each segment in this chunk
            for seg_idx in segment_indices[:1]:  # Only save for first segment to avoid duplicates
                if seg_idx not in transcript_map:
                    continue
                
                transcript = transcript_map[seg_idx]
                
                # Check if embedding already exists
                existing_embedding = db.query(YouTubeEmbedding).filter(
                    YouTubeEmbedding.transcript_id == transcript.id
                ).first()
                
                if existing_embedding:
                    # Update existing embedding
                    try:
                        qdrant_point_id = f"video_{video_record.id}_transcript_{transcript.id}"
                        existing_embedding.qdrant_point_id = qdrant_point_id
                        existing_embedding.embedding_model = embedding_model
                        existing_embedding.embedding_dimension = embedding_dimension
                        # similarity_score will be calculated during query/search operations
                        # For now, set to None (will be updated when query is performed)
                        existing_embedding.similarity_score = None
                        embedding_saved_count += 1
                    except Exception as e:
                        embedding_error_count += 1
                        logger.warning(f"Failed to update embedding for transcript {transcript.id}: {e}")
                else:
                    # Create new embedding record
                    try:
                        qdrant_point_id = f"video_{video_record.id}_transcript_{transcript.id}"
                        embedding_record = YouTubeEmbedding(
                            video_id=video_record.id,
                            transcript_id=transcript.id,
                            qdrant_point_id=qdrant_point_id,
                            qdrant_collection="youtube_transcripts",
                            embedding_model=embedding_model,
                            embedding_dimension=embedding_dimension,
                            # similarity_score will be calculated during query/search operations
                            # For now, set to None (will be updated when query is performed)
                            similarity_score=None,
                        )
                        db.add(embedding_record)
                        embedding_saved_count += 1
                    except Exception as e:
                        embedding_error_count += 1
                        logger.warning(f"Failed to save embedding for transcript {transcript.id}: {e}")
        
        db.commit()
        
        if embedding_saved_count > 0:
            logger.info(f"Saved {embedding_saved_count} embeddings to YouTubeEmbedding table")
        if embedding_error_count > 0:
            logger.warning(f"Failed to save {embedding_error_count} embeddings to YouTubeEmbedding table")

        return {
            "video_id": video_record.id,
            "youtube_video_id": video_record.video_id,
            "status": "success",
            "raw_audio": result.get("raw_audio"),
            "wav_audio": result.get("wav_audio"),
            "transcription": {
                "full_text": transcription_result.get("full_text", ""),
                "segments_count": len(segments),
                "language": transcription_result.get("language"),
                "language_probability": transcription_result.get("language_probability"),
                "timestamp_alignment": transcription_result.get("metadata", {}).get("timestamp_alignment", {})
            },
            "chunking": {
                "chunks_count": len(chunks_with_embeddings),
                "strategy": "hybrid",
                "embedding_dimension": embedding_dimension,
                "chunks": chunks_with_embeddings[:5] if len(chunks_with_embeddings) > 5 else chunks_with_embeddings
            },
            "message": "Video processed, transcribed, chunked, and saved to database successfully"
        }
    except ValueError as error:
        logger.error("Invalid URL: %s", str(error))
        raise HTTPException(status_code=400, detail=f"Invalid YouTube URL: {str(error)}") from error
    except Exception as error:
        logger.exception("Processing failed")
        raise HTTPException(status_code=500, detail=str(error)) from error
