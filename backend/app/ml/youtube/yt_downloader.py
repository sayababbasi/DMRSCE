import re
from pathlib import Path
from typing import Optional, Dict, Any
import yt_dlp
from app.core.utils import get_logger

logger = get_logger()

def _validate_youtube_url(url: str) -> bool:
    """Check if the URL is a valid YouTube URL."""
    if not url or not isinstance(url, str):
        return False

    youtube_pattern = re.compile(
        r'(https?://)?(www\.)?(youtube|youtu|youtube-nocookie)\.(com|be)/'
        r'(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})'
    )
    return bool(youtube_pattern.match(url.strip()))

def get_video_info(url: str) -> Dict[str, Any]:
    """
    Get YouTube video information without downloading using yt-dlp.

    Args:
        url: YouTube video URL

    Returns:
        Dictionary with video information (title, length, author, etc.)

    Raises:
        ValueError: If URL is invalid
        RuntimeError: If video is unavailable
    """
    if not _validate_youtube_url(url):
        logger.error("Invalid YouTube URL: %s", url)
        raise ValueError(f"Invalid YouTube URL: {url}")

    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            return {
                "video_id": info.get('id') or info.get('display_id'),  # YouTube video ID
                "title": info.get('title', 'Unknown'),
                "length": info.get('duration', 0),
                "author": info.get('uploader', 'Unknown'),
                "channel_id": info.get('channel_id'),
                "channel": info.get('channel', info.get('uploader', 'Unknown')),
                "views": info.get('view_count', 0),
                "description": info.get('description', ''),
                "thumbnail_url": info.get('thumbnail', ''),
                "upload_date": info.get('upload_date'),
            }
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        if "Private video" in error_msg or "unavailable" in error_msg.lower():
            logger.error("Video is unavailable: %s", url)
            raise RuntimeError(f"Video is unavailable: {url}") from e
        else:
            logger.exception("Error getting video info")
            raise RuntimeError(f"Failed to get video info: {error_msg}") from e
    except Exception as e:
        logger.exception("Error getting video info")
        raise RuntimeError(f"Failed to get video info: {str(e)}") from e

def download_audio(url: str, output_dir: Path, filename: Optional[str] = None) -> Path:
    """
    Download audio from YouTube video using yt-dlp and save it as audio file.

    Args:
        url: YouTube video URL
        output_dir: Directory to save the downloaded file
        filename: Optional custom filename (without extension)

    Returns:
        Path to downloaded audio file

    Raises:
        ValueError: If URL is invalid
        RuntimeError: If download fails
    """
    logger.info("Downloading audio from: %s", url)

    # Check if URL is valid
    if not _validate_youtube_url(url):
        logger.error("Invalid YouTube URL: %s", url)
        raise ValueError(f"Invalid YouTube URL: {url}")

    # Create output directory if it doesn't exist
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error("Couldn't create output directory: %s", output_dir)
        raise RuntimeError(f"Failed to create output directory: {str(e)}") from e

    try:
        # Configure yt-dlp options for audio download
        output_template = str(output_dir / "%(title)s.%(ext)s")
        if filename:
            output_template = str(output_dir / f"{filename}.%(ext)s")
        
        ydl_opts = {
            'format': 'bestaudio/best',  # Best audio quality
            'outtmpl': output_template,
            'quiet': False,
            'no_warnings': False,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }

        logger.info("Getting video info and downloading...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info first to get video details
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'video')
            duration = info.get('duration', 0)
            logger.info("Video: %s (%d seconds, %.1f minutes)",
                       title, duration, duration / 60 if duration else 0)
            
            # Download the audio
            ydl.download([url])
        
        # Find the downloaded file
        # yt-dlp might add extension, so search for files matching the pattern
        downloaded_files = list(output_dir.glob(f"{filename}*" if filename else "*"))
        
        # Filter for audio files
        audio_extensions = ['.mp3', '.m4a', '.webm', '.opus', '.ogg', '.mp4']
        audio_file = None
        for ext in audio_extensions:
            if filename:
                potential_file = output_dir / f"{filename}{ext}"
            else:
                # Find file with this extension
                potential_files = [f for f in downloaded_files if f.suffix.lower() == ext]
                if potential_files:
                    potential_file = potential_files[0]
                else:
                    continue
            
            if potential_file.exists():
                audio_file = potential_file
                break
        
        # If no file found with expected name, get the most recently created audio file
        if audio_file is None:
            audio_files = [f for f in downloaded_files if f.suffix.lower() in audio_extensions]
            if audio_files:
                # Get most recently modified
                audio_file = max(audio_files, key=lambda p: p.stat().st_mtime)
        
        if audio_file is None or not audio_file.exists():
            logger.error("Download failed - file not found")
            raise RuntimeError(f"Download failed: file not found in {output_dir}")

        file_size = audio_file.stat().st_size / (1024 * 1024)
        logger.info("Download complete: %s (%.2f MB)", audio_file.name, file_size)

        return audio_file

    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        if "Private video" in error_msg or "unavailable" in error_msg.lower():
            logger.error("Video is unavailable or private: %s", url)
            raise RuntimeError(f"Video is unavailable or private: {url}") from e
        else:
            logger.exception("yt-dlp download error")
            raise RuntimeError(f"Download error: {error_msg}") from e
    except Exception as e:
        logger.exception("Unexpected error during download")
        raise RuntimeError(f"Unexpected error: {str(e)}") from e
