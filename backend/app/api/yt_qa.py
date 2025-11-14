from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.db.postgres import get_db
from app.ml.youtube.yt_pipeline import process_video
from app.ml.speech.whisper_infer import transcribe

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
        video_id = str(uuid4())
        output_dir = YOUTUBE_DIR / video_id
        
        result = process_video(
            url=str(payload.url),
            output_dir=output_dir,
            db=db
        )

        video_record = result.get("video_record")
        if not video_record:
            raise RuntimeError("Failed to save video to database")

        wav_audio_path = Path(result.get("wav_audio"))
        transcription_result = transcribe(
            audio_path=wav_audio_path,
            db=db,
            video_id=video_record.id
        )

        return {
            "video_id": video_record.id,
            "youtube_video_id": video_record.video_id,
            "status": "success",
            "raw_audio": result.get("raw_audio"),
            "wav_audio": result.get("wav_audio"),
            "transcription": {
                "full_text": transcription_result.get("full_text", ""),
                "segments_count": len(transcription_result.get("segments", []))
            },
            "message": "Video processed, transcribed, and saved to database successfully"
        }
    except ValueError as error:
        logger.error("Invalid URL: %s", str(error))
        raise HTTPException(status_code=400, detail=f"Invalid YouTube URL: {str(error)}") from error
    except Exception as error:
        logger.exception("Processing failed")
        raise HTTPException(status_code=500, detail=str(error)) from error
