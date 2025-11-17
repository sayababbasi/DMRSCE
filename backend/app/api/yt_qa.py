import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.db.postgres import get_db
from app.db.models import YouTubeTranscriptChunk
from app.ml.youtube.yt_pipeline import process_video
from app.ml.speech.whisper_infer import transcribe
from app.ml.youtube.transcript_chunker import chunk_transcript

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
    """Download audio from YouTube video, convert to WAV, transcribe, and save to database."""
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

        # Chunk the transcript for embeddings
        segments = transcription_result.get("segments", [])
        chunks = chunk_transcript(
            segments=segments,
            video_id=video_record.id,
            strategy="hybrid"
        )

        db.query(YouTubeTranscriptChunk).filter(YouTubeTranscriptChunk.video_id == video_record.id).delete()

        for chunk in chunks:
            db.add(
                YouTubeTranscriptChunk(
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
            )

        video_record.total_chunks = len(chunks)
        video_record.chunk_strategy = "hybrid"
        db.commit()
        db.refresh(video_record)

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
                "chunks_count": len(chunks),
                "strategy": "hybrid",
                "chunks": chunks[:5] if len(chunks) > 5 else chunks  # Return first 5 chunks as sample
            },
            "message": "Video processed, transcribed, chunked, and saved to database successfully"
        }
    except ValueError as error:
        logger.error("Invalid URL: %s", str(error))
        raise HTTPException(status_code=400, detail=f"Invalid YouTube URL: {str(error)}") from error
    except Exception as error:
        logger.exception("Processing failed")
        raise HTTPException(status_code=500, detail=str(error)) from error
