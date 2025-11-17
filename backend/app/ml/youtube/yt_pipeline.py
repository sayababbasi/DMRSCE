from pathlib import Path
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.ml.youtube.yt_downloader import download_audio, get_video_info
from app.ml.youtube.audio_extractor import extract_wav, check_audio_quality
from app.db.models import YouTubeVideo, YouTubeAudioFile
import re
from datetime import datetime

logger = get_logger()


def _extract_youtube_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL.
    
    Supports:
    - Standard: youtube.com/watch?v=VIDEO_ID
    - Short: youtu.be/VIDEO_ID
    - Embed: youtube.com/embed/VIDEO_ID
    - Shorts: youtube.com/shorts/VIDEO_ID
    """
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/shorts\/)([^&\n?#/]+)',
        r'youtube\.com\/.*[?&]v=([^&\n?#]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            # YouTube video IDs are always 11 characters
            if len(video_id) == 11:
                return video_id
    return None


def process_video(
    url: str,
    output_dir: Path,
    db: Optional[Session] = None,
    user_id: int = 1,
    normalize_audio: bool = False,
    sample_rate: int = 16000
) -> Dict[str, Any]:
    """
    Download audio from YouTube and convert it to WAV format.
    Optionally saves to database if db session is provided.

    Args:
        url: YouTube video URL
        output_dir: Output directory for downloaded and processed files
        db: Optional database session for saving to database
        user_id: User ID for database record
        normalize_audio: Whether to normalize audio levels
        sample_rate: Target sample rate for WAV output (default: 16000 Hz)

    Returns:
        Dictionary with processing results including video_record if db provided
    """
    logger.info("Processing video: %s", url)

    try:
        video_info = get_video_info(url)
        logger.info("Video: %s (%.1f minutes)", video_info["title"], video_info["length"] / 60)

        raw_audio = download_audio(url, output_dir=output_dir / "raw")
        logger.info("Downloaded: %s", raw_audio.name)

        raw_quality = check_audio_quality(raw_audio)
        logger.info("Raw audio quality: %d Hz, %d channels",
                   raw_quality["sample_rate"], raw_quality["channels"])

        wav_output = output_dir / "processed" / (raw_audio.stem + ".wav")
        wav_audio = extract_wav(
            raw_audio,
            wav_output,
            sample_rate=sample_rate,
            normalize=normalize_audio
        )
        logger.info("Converted: %s", wav_audio.name)

        wav_quality = check_audio_quality(wav_audio, min_sample_rate=sample_rate)

        video_record = None
        if db:
            # Try to extract video ID from URL first (fastest method)
            youtube_id = _extract_youtube_id(url)
            
            # If extraction failed, try to get it from video_info (from yt-dlp)
            if not youtube_id:
                youtube_id = video_info.get("video_id")
            
            # If still no ID, raise an error instead of using full URL
            if not youtube_id:
                raise ValueError(f"Could not extract video ID from URL: {url}. Please provide a valid YouTube URL.")
            
            # Ensure video_id is not longer than 50 characters (database constraint)
            # YouTube video IDs are typically 11 characters, but we'll be safe
            if len(youtube_id) > 50:
                logger.warning(f"Video ID '{youtube_id}' is longer than 50 chars, truncating")
                youtube_id = youtube_id[:50]
            
            published_at = None
            if video_info.get("upload_date"):
                try:
                    upload_date_str = str(video_info.get("upload_date"))
                    if len(upload_date_str) == 8:
                        published_at = datetime.strptime(upload_date_str, "%Y%m%d")
                except:
                    pass

            video_record = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == youtube_id).first()

            if video_record:
                logger.info("Video already exists (ID: %s), refreshing metadata", video_record.id)
                db.query(YouTubeAudioFile).filter(YouTubeAudioFile.video_id == video_record.id).delete()
                video_record.video_url = url
                video_record.title = video_info.get("title", "Unknown")
                video_record.description = (video_info.get("description") or "")[:1000] or None
                video_record.channel_name = video_info.get("channel") or video_info.get("author", "Unknown")
                video_record.channel_id = video_info.get("channel_id")
                video_record.duration_seconds = int(video_info.get("length", 0))
                video_record.view_count = video_info.get("views", 0)
                video_record.like_count = video_info.get("likes", 0)
                video_record.published_at = published_at
                video_record.audio_file_path = str(raw_audio)
                video_record.wav_file_path = str(wav_audio)
                video_record.is_downloaded = True
                video_record.is_transcribed = False
                video_record.is_indexed = False
                video_record.total_segments = 0
                video_record.total_chunks = 0
                video_record.chunk_strategy = None
                db.commit()
                db.refresh(video_record)
            else:
                video_record = YouTubeVideo(
                    user_id=user_id,
                    video_id=youtube_id,
                    video_url=url,
                    title=video_info.get("title", "Unknown"),
                    description=video_info.get("description", "")[:1000] if video_info.get("description") else None,
                    channel_name=video_info.get("channel") or video_info.get("author", "Unknown"),
                    channel_id=video_info.get("channel_id"),
                    duration_seconds=int(video_info.get("length", 0)),
                    view_count=video_info.get("views", 0),
                    like_count=video_info.get("likes", 0),
                    published_at=published_at,
                    audio_file_path=str(raw_audio),
                    wav_file_path=str(wav_audio),
                    is_downloaded=True
                )
                db.add(video_record)
                db.commit()
                db.refresh(video_record)
                logger.info(f"Saved video to database: {video_record.id} - {video_record.title}")

            raw_audio_record = YouTubeAudioFile(
                video_id=video_record.id,
                file_type="raw_mp3",
                file_path=str(raw_audio),
                file_size=int(raw_audio.stat().st_size) if raw_audio.exists() else 0,
                sample_rate=raw_quality.get("sample_rate"),
                channels=raw_quality.get("channels"),
                bitrate=raw_quality.get("bitrate"),
                duration_seconds=raw_quality.get("duration"),
                is_processed=False,
                processing_notes="Downloaded from YouTube, original format"
            )
            db.add(raw_audio_record)

            wav_audio_record = YouTubeAudioFile(
                video_id=video_record.id,
                file_type="wav",
                file_path=str(wav_audio),
                file_size=int(wav_audio.stat().st_size) if wav_audio.exists() else 0,
                sample_rate=wav_quality.get("sample_rate"),
                channels=wav_quality.get("channels"),
                bitrate=wav_quality.get("bitrate"),
                duration_seconds=wav_quality.get("duration"),
                is_processed=True,
                processing_notes=f"Converted to WAV, {sample_rate}Hz, mono"
            )
            db.add(wav_audio_record)
            db.commit()
            logger.info("Saved audio files to database")

        return {
            "raw_audio": str(raw_audio),
            "wav_audio": str(wav_audio),
            "status": "success",
            "message": "Audio downloaded and extracted successfully",
            "video_info": video_info,
            "raw_quality": raw_quality,
            "wav_quality": wav_quality,
            "video_record": video_record
        }

    except Exception as e:
        logger.error("Pipeline failed: %s", str(e))
        raise
