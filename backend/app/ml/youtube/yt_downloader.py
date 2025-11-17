import re
import time
from pathlib import Path
from typing import Optional, Dict, Any
import unicodedata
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
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.youtube.com/',
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            return {
                "video_id": info.get('id') or info.get('display_id'),
                "title": info.get('title', 'Unknown'),
                "length": info.get('duration', 0),
                "author": info.get('uploader', 'Unknown'),
                "channel_id": info.get('channel_id'),
                "channel": info.get('channel', info.get('uploader', 'Unknown')),
                "views": info.get('view_count', 0),
                "likes": info.get('like_count', 0),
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

def _sanitize_filename(name: str) -> str:
    invalid_chars = '<>:"/\\|?*\uff5c'
    normalized = unicodedata.normalize("NFKD", name)
    return "".join("_" if ch in invalid_chars or ord(ch) < 32 else ch for ch in normalized).strip() or "video"


def download_audio(url: str, output_dir: Path, filename: Optional[str] = None, max_retries: int = 3) -> Path:
    """
    Download audio from YouTube video using yt-dlp and save it as audio file.
    Includes retry mechanism and improved error handling.

    Args:
        url: YouTube video URL
        output_dir: Directory to save the downloaded file
        filename: Optional custom filename (without extension)
        max_retries: Maximum number of retry attempts (default: 3)

    Returns:
        Path to downloaded audio file

    Raises:
        ValueError: If URL is invalid
        RuntimeError: If download fails after all retries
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

    # Try multiple download strategies
    download_strategies = [
        {
            'format': 'bestaudio/best',
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        },
        {
            'format': 'worstaudio/worst',  # Fallback to worst quality if best fails
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        },
        {
            'format': '251/250/249/140',  # Specific audio format IDs
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        },
    ]

    last_error = None
    
    for attempt in range(max_retries):
        for strategy_idx, strategy in enumerate(download_strategies):
            try:
                logger.info("Getting video info and downloading... (Attempt %d/%d, Strategy %d/%d)", 
                           attempt + 1, max_retries, strategy_idx + 1, len(download_strategies))
                
                # Configure yt-dlp options for audio download
                output_template = str(output_dir / "%(title)s.%(ext)s")
                
                ydl_opts = {
                    'format': strategy['format'],
                    'outtmpl': output_template,
                    'quiet': False,
                    'no_warnings': False,
                    'user_agent': strategy['user_agent'],
                    'referer': 'https://www.youtube.com/',
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }],
                    'noplaylist': True,
                    'ignoreerrors': False,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    
                    if not info:
                        raise RuntimeError("Failed to extract video info")
                    
                    title = info.get('title', 'video')
                    duration = info.get('duration', 0)
                    logger.info(
                        "Video: %s (%d seconds, %.1f minutes)",
                        title,
                        duration,
                        duration / 60 if duration else 0,
                    )

                    safe_base = _sanitize_filename(filename or title)
                    output_template = str(output_dir / f"{safe_base}.%(ext)s")
                    
                    # Fix outtmpl format - yt-dlp expects dict with 'default' key
                    if isinstance(ydl.params.get("outtmpl"), dict):
                        ydl.params["outtmpl"]["default"] = output_template
                    else:
                        ydl.params["outtmpl"] = {"default": output_template}
                    
                    ydl.download([url])
                
                # If we reach here, download was successful
                # Now find the downloaded file
                glob_base = safe_base or "*"
                downloaded_files = list(output_dir.glob(f"{glob_base}*"))
                
                # Filter for audio files
                audio_extensions = ['.mp3', '.m4a', '.webm', '.opus', '.ogg', '.mp4']
                audio_file = None
                for ext in audio_extensions:
                    if filename:
                        safe_name = _sanitize_filename(filename)
                        potential_file = output_dir / f"{safe_name}{ext}"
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
                last_error = e
                
                if "Private video" in error_msg or "unavailable" in error_msg.lower():
                    logger.error("Video is unavailable or private: %s", url)
                    raise RuntimeError(f"Video is unavailable or private: {url}") from e
                elif "403" in error_msg or "Forbidden" in error_msg:
                    logger.warning("403 Forbidden error (attempt %d/%d, strategy %d/%d). Trying next strategy...", 
                                 attempt + 1, max_retries, strategy_idx + 1, len(download_strategies))
                    if strategy_idx < len(download_strategies) - 1:
                        continue  # Try next strategy
                    elif attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 2  # Exponential backoff
                        logger.info("Waiting %d seconds before retry...", wait_time)
                        time.sleep(wait_time)
                        continue  # Retry with first strategy
                    else:
                        raise RuntimeError(f"Download failed after {max_retries} attempts: {error_msg}") from e
                else:
                    logger.warning("Download error (attempt %d/%d, strategy %d/%d): %s", 
                                 attempt + 1, max_retries, strategy_idx + 1, len(download_strategies), error_msg)
                    if strategy_idx < len(download_strategies) - 1:
                        continue  # Try next strategy
                    elif attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 2
                        logger.info("Waiting %d seconds before retry...", wait_time)
                        time.sleep(wait_time)
                        continue
                    else:
                        raise RuntimeError(f"Download error: {error_msg}") from e
                        
            except Exception as e:
                last_error = e
                logger.warning("Unexpected error (attempt %d/%d, strategy %d/%d): %s", 
                             attempt + 1, max_retries, strategy_idx + 1, len(download_strategies), str(e))
                if strategy_idx < len(download_strategies) - 1:
                    continue
                elif attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.info("Waiting %d seconds before retry...", wait_time)
                    time.sleep(wait_time)
                    continue
                else:
                    raise RuntimeError(f"Unexpected error: {str(e)}") from e
        else:
            # If inner loop completed without break, continue to next attempt
            continue
        # If we break from inner loop, we succeeded
        break
    else:
        # If all attempts failed
        if last_error:
            raise RuntimeError(f"Download failed after {max_retries} attempts with all strategies") from last_error
        else:
            raise RuntimeError(f"Download failed after {max_retries} attempts")
