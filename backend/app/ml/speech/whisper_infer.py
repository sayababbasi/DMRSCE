import gc
import threading
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
import whisper
import torch
import numpy as np
from app.core.config import get_settings
from app.core.utils import get_logger
from app.ml.youtube.audio_extractor import get_audio_info

logger = get_logger()
settings = get_settings()

if not torch.cuda.is_available():
    import multiprocessing
    cpu_count = multiprocessing.cpu_count()
    num_threads = cpu_count
    torch.set_num_threads(num_threads)
    torch.set_num_interop_threads(num_threads)
    torch.backends.mkldnn.enabled = True
    logger.info(f"CPU optimization: Using {num_threads} threads for PyTorch")
_model_lock = threading.Lock()
_whisper_model: Optional[Any] = None
_model_loaded = False


def _get_device() -> str:
    device = settings.WHISPER_DEVICE.lower()
    
    if device in ("auto", "cuda") and torch.cuda.is_available():
        logger.info("Using CUDA device for Whisper")
        return "cuda"
    
    if device == "auto":
        logger.info("CUDA not available, using CPU device for Whisper")
    else:
        logger.info("Using CPU device for Whisper")
    return "cpu"


def _clean_whisper_cache(model_size: str):
    try:
        cache_dir = Path.home() / ".cache" / "whisper"
        cache_file = cache_dir / f"{model_size}.pt"
        
        if cache_file.exists():
            file_size_mb = cache_file.stat().st_size / (1024 * 1024)
            expected_sizes = {
                "tiny": 39, "base": 74, "small": 244, 
                "medium": 769, "large": 1550, "large-v2": 1550
            }
            expected_size = expected_sizes.get(model_size, 0)
            
            if expected_size > 0 and file_size_mb < expected_size * 0.5:
                logger.warning(
                    f"Found corrupt/incomplete model in cache: {cache_file} "
                    f"({file_size_mb:.1f}MB, expected ~{expected_size}MB). Deleting..."
                )
                try:
                    cache_file.unlink()
                    logger.info(f"Deleted corrupt cache file: {cache_file}")
                except Exception as e:
                    logger.warning(f"Could not delete cache file: {e}")
    except Exception as e:
        logger.debug(f"Could not clean Whisper cache: {e}")


def _load_whisper_model() -> Any:
    """
    Load Whisper model with lazy loading and caching.
    Thread-safe singleton pattern.
    
    Returns:
        Loaded Whisper model instance
    """
    global _whisper_model, _model_loaded
    
    # Double-check locking pattern for thread safety
    if _model_loaded and _whisper_model is not None:
        return _whisper_model
    
    with _model_lock:
        # Check again after acquiring lock
        if _model_loaded and _whisper_model is not None:
            return _whisper_model
        
        model_size = settings.WHISPER_MODEL_SIZE
        model_path = settings.whisper_model_path
        device = _get_device()
        _clean_whisper_cache(model_size)

        model_file_path = None
        download_root = None

        possible_model_file = model_path.parent / f"{model_size}.pt"
        if possible_model_file.exists():
            model_file_path = str(possible_model_file)
            logger.info(f"Found model file at: {model_file_path}")
        elif model_path.exists() and model_path.is_dir():
            model_file_in_dir = model_path / f"{model_size}.pt"
            if model_file_in_dir.exists():
                model_file_path = str(model_file_in_dir)
                logger.info(f"Found model file at: {model_file_path}")
            else:
                download_root = str(model_path.parent)
                logger.info(
                    f"whisper-small folder found but it contains HuggingFace format (not OpenAI Whisper .pt format). "
                    f"Will download OpenAI Whisper model to: {download_root}"
                )
        else:
            download_root = str(model_path.parent)
            logger.warning(
                f"Whisper model directory not found at {model_path}. "
                f"Will download model to: {download_root}"
            )
        
        logger.info(
            f"Loading Whisper model: size={model_size}, device={device}"
        )
        if model_file_path:
            logger.info(f"Using local model file: {model_file_path}")
        elif download_root:
            logger.info(f"Using download_root: {download_root}")
        
        try:
            if model_file_path:
                # Validate file before loading
                model_file = Path(model_file_path)
                if not model_file.exists():
                    logger.warning(f"Model file not found: {model_file_path}, will download")
                    model_file_path = None
                else:
                    file_size_mb = model_file.stat().st_size / (1024 * 1024)
                    expected_sizes = {
                        "tiny": 39, "base": 74, "small": 244, 
                        "medium": 769, "large": 1550, "large-v2": 1550
                    }
                    expected_size = expected_sizes.get(model_size, 0)
                    
                    if expected_size > 0 and file_size_mb < expected_size * 0.5:
                        logger.warning(
                            f"Model file seems too small ({file_size_mb:.1f}MB, expected ~{expected_size}MB). "
                            "File may be corrupt or incomplete. Deleting and will download fresh copy."
                        )
                        try:
                            model_file.unlink()
                            logger.info(f"Deleted incomplete/corrupt model file: {model_file_path}")
                        except Exception as e:
                            logger.warning(f"Could not delete corrupt file: {e}")
                        model_file_path = None
                    else:
                        logger.info(f"Model file size: {file_size_mb:.1f}MB (expected ~{expected_size}MB)")
            
            if model_file_path:
                try:
                    load_kwargs = {"device": device}
                    
                    if device == "cpu":
                        torch.backends.mkldnn.enabled = True
                    
                    _whisper_model = whisper.load_model(model_file_path, **load_kwargs)
                    _whisper_model.eval()
                    for param in _whisper_model.parameters():
                        param.requires_grad = False
                    
                    logger.info(f"Model loaded successfully from local file: {model_file_path}")
                except (RuntimeError, OSError, ValueError) as load_error:
                    error_msg = str(load_error).lower()
                    if "zip archive" in error_msg or "corrupt" in error_msg or "failed reading" in error_msg:
                        logger.error(
                            f"Model file appears to be corrupt: {model_file_path}\n"
                            f"Error: {load_error}\n"
                            "Will attempt to download a fresh copy."
                        )
                        try:
                            Path(model_file_path).unlink()
                            logger.info(f"Deleted corrupt model file: {model_file_path}")
                        except Exception:
                            pass
                        model_file_path = None
                    else:
                        raise
            
            if not model_file_path:
                offline_mode = os.getenv("WHISPER_OFFLINE_MODE", "false").lower() == "true"
                
                if offline_mode:
                    logger.error(
                        f"Offline mode enabled but model file not found: {model_size}.pt\n"
                        f"Expected location: {model_path.parent / f'{model_size}.pt'}\n"
                        "Please download the model first with internet connection, or disable offline mode."
                    )
                    raise FileNotFoundError(
                        f"Whisper model not found in offline mode. "
                        f"Expected: {model_path.parent / f'{model_size}.pt'}\n"
                        "Download the model first with internet, then enable offline mode."
                    )
                
                logger.info(f"Downloading/loading model from: {download_root or 'default location'}")
                logger.info("Note: This may take several minutes depending on your internet speed.")
                model_sizes_mb = {"tiny": 39, "base": 74, "small": 244, "medium": 769, "large": 1550}
                size_mb = model_sizes_mb.get(model_size, 244)
                logger.info(f"Model size: ~{size_mb}MB for '{model_size}' model")
                
                try:
                    load_kwargs = {
                        "device": device,
                        "download_root": download_root,
                    }
                    
                    _whisper_model = whisper.load_model(
                        model_size,
                        **load_kwargs
                    )
                    
                    _whisper_model.eval()
                    for param in _whisper_model.parameters():
                        param.requires_grad = False
                    
                    if download_root:
                        logger.info(f"Model successfully downloaded/loaded to: {download_root}")
                        logger.info("Model is now saved locally. You can enable offline mode for future runs.")
                except (OSError, IOError, Exception) as download_error:
                    error_msg = str(download_error).lower()
                    if "getaddrinfo" in error_msg or "network" in error_msg or "connection" in error_msg:
                        logger.error(
                            f"Network error during download: {download_error}\n"
                            "Please check your internet connection and try again.\n"
                            "Tip: Once model is downloaded, you can use offline mode by setting WHISPER_OFFLINE_MODE=true"
                        )
                        raise RuntimeError(
                            f"Model download failed due to network error: {download_error}\n"
                            "Please ensure you have a stable internet connection and try again.\n"
                            "After first download, model will work offline."
                        ) from download_error
                    else:
                        raise
            
            _model_loaded = True
            logger.info("Whisper model loaded successfully")
            if device == "cuda" and torch.cuda.is_available():
                memory_mb = torch.cuda.memory_allocated() / (1024 * 1024)
                logger.info(f"Model GPU memory usage: {memory_mb:.2f} MB")
            
            return _whisper_model
            
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {str(e)}")
            _model_loaded = False
            raise RuntimeError(f"Whisper model loading failed: {str(e)}") from e


def _extract_word_timestamps(segment: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract word-level timestamps from Whisper segment if available.
    
    Args:
        segment: Whisper segment dictionary
        
    Returns:
        List of word-level timestamps with text, start, end times
    """
    words = []
    if "words" in segment:
        for word in segment["words"]:
            words.append({
                "word": word.get("word", "").strip(),
                "start": round(word.get("start", 0.0), 3),
                "end": round(word.get("end", 0.0), 3),
                "probability": round(word.get("probability", 0.0), 4)
            })
    return words


def _detect_segment_boundary(segment: Dict[str, Any], next_segment: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Detect intelligent segment boundaries based on sentence breaks and pauses.
    
    Args:
        segment: Current segment
        next_segment: Next segment (if available)
        
    Returns:
        Dictionary with boundary information
    """
    text = segment.get("text", "").strip()
    start = segment.get("start", 0.0)
    end = segment.get("end", 0.0)
    
    # Detect sentence endings
    sentence_endings = ['.', '!', '?', '।', '।', '。']
    ends_with_sentence = any(text.endswith(ending) for ending in sentence_endings)
    
    # Calculate pause duration if next segment exists
    pause_duration = 0.0
    if next_segment:
        pause_duration = next_segment.get("start", 0.0) - end
    
    # Determine boundary type
    boundary_type = "none"
    if ends_with_sentence:
        boundary_type = "sentence_end"
    elif pause_duration > 1.0:  # Pause > 1 second
        boundary_type = "long_pause"
    elif pause_duration > 0.5:  # Pause > 0.5 seconds
        boundary_type = "short_pause"
    
    return {
        "boundary_type": boundary_type,
        "ends_with_sentence": ends_with_sentence,
        "pause_duration": round(pause_duration, 2),
        "is_natural_break": ends_with_sentence or pause_duration > 0.5
    }


def _verify_timestamp_alignment(segments: List[Dict[str, Any]], audio_duration: float) -> Dict[str, Any]:
    """
    Verify timestamp alignment and detect any issues.
    
    Args:
        segments: List of transcript segments
        audio_duration: Total audio duration in seconds
        
    Returns:
        Dictionary with alignment verification results
    """
    if not segments:
        return {
            "is_valid": False,
            "issues": ["No segments found"],
            "coverage": 0.0
        }
    
    issues = []
    total_covered = 0.0
    prev_end = 0.0
    
    for i, seg in enumerate(segments):
        start = seg.get("start", 0.0)
        end = seg.get("end", 0.0)
        
        # Check for negative or invalid timestamps
        if start < 0 or end < 0:
            issues.append(f"Segment {i}: Negative timestamps (start={start}, end={end})")
        
        # Check for start >= end
        if start >= end:
            issues.append(f"Segment {i}: Start time >= end time (start={start}, end={end})")
        
        # Check for gaps or overlaps
        if i > 0:
            gap = start - prev_end
            if gap > 2.0:  # Gap > 2 seconds
                issues.append(f"Segment {i}: Large gap detected ({gap:.2f}s) between segments")
            elif gap < -0.1:  # Overlap > 0.1 seconds (small overlaps are OK)
                issues.append(f"Segment {i}: Overlap detected ({abs(gap):.2f}s) between segments")
        
        # Check if segment exceeds audio duration
        if end > audio_duration + 1.0:  # Allow 1 second tolerance
            issues.append(f"Segment {i}: End time ({end:.2f}s) exceeds audio duration ({audio_duration:.2f}s)")
        
        total_covered += (end - start)
        prev_end = end
    
    coverage = (total_covered / audio_duration * 100) if audio_duration > 0 else 0.0
    
    return {
        "is_valid": len(issues) == 0,
        "issues": issues,
        "coverage": round(coverage, 2),
        "total_segments": len(segments),
        "audio_duration": audio_duration,
        "covered_duration": round(total_covered, 2)
    }


def _structure_transcription_output(
    raw_result: Dict[str, Any],
    audio_path: Path,
    chunk_info: Optional[Dict[str, Any]] = None,
    video_metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Structure Whisper transcription output into a consistent JSON format.
    Enhanced with word-level timestamps, boundary detection, and alignment verification.
    
    Args:
        raw_result: Raw Whisper transcription result
        audio_path: Path to the audio file
        chunk_info: Optional information about chunking if used
        video_metadata: Optional video metadata (title, duration, etc.)
        
    Returns:
        Structured transcription output with text, timestamps, confidence
    """
    # Extract segments with timestamps and confidence
    segments = []
    if "segments" in raw_result:
        for idx, seg in enumerate(raw_result["segments"]):
            next_seg = raw_result["segments"][idx + 1] if idx + 1 < len(raw_result["segments"]) else None
            
            segment_data = {
                "id": seg.get("id", len(segments)),
                "start": round(seg.get("start", 0.0), 2),
                "end": round(seg.get("end", 0.0), 2),
                "text": seg.get("text", "").strip(),
                "no_speech_prob": round(seg.get("no_speech_prob", 0.0), 4),
                "compression_ratio": round(seg.get("compression_ratio", 0.0), 4),
                "avg_logprob": round(seg.get("avg_logprob", 0.0), 4),
            }

            confidence = min(max((segment_data["avg_logprob"] + 1.0) / 1.0, 0.0), 1.0)
            segment_data["confidence"] = round(confidence, 4)
            
            # Extract word-level timestamps if available
            word_timestamps = _extract_word_timestamps(seg)
            if word_timestamps:
                segment_data["words"] = word_timestamps
            
            # Detect segment boundaries
            boundary_info = _detect_segment_boundary(segment_data, next_seg)
            segment_data["boundary"] = boundary_info
            
            segments.append(segment_data)
    
    full_text = raw_result.get("text", "").strip()
    
    # Improve language detection for Urdu/Hindi
    detected_language = raw_result.get("language", "unknown")
    language_probs = raw_result.get("language_probs", {})
    
    # Normalize language codes (Whisper may return 'ur' or 'hi' variants)
    if detected_language in ['ur', 'ur-PK', 'ur-IN']:
        detected_language = 'ur'
    elif detected_language in ['hi', 'hi-IN']:
        detected_language = 'hi'
    
    # If language probability is low, try to detect from text content
    if detected_language == "unknown" or (language_probs and language_probs.get(detected_language, 0) < 0.3):
        # Simple heuristic: check for Urdu/Hindi characters
        if any('\u0600' <= char <= '\u06FF' for char in full_text):  # Urdu/Arabic script range
            detected_language = 'ur'
            logger.info("Detected Urdu from text content")
        elif any('\u0900' <= char <= '\u097F' for char in full_text):  # Devanagari script range
            detected_language = 'hi'
            logger.info("Detected Hindi from text content")
    
    language_prob = round(language_probs.get(detected_language, 0.0), 4) if language_probs else 0.0

    actual_duration = raw_result.get("duration", 0.0)
    
    if "segments" in raw_result and raw_result["segments"]:
        last_segment_end = max(seg.get("end", 0.0) for seg in raw_result["segments"])
        actual_duration = max(last_segment_end, actual_duration)
    elif actual_duration <= 0:
        try:
            audio_info = get_audio_info(audio_path)
            if audio_info.duration and audio_info.duration > 0:
                actual_duration = audio_info.duration
        except Exception:
            pass
    
    # Verify timestamp alignment
    alignment_verification = _verify_timestamp_alignment(segments, actual_duration)
    
    # Build metadata
    metadata = {
        "model_size": settings.WHISPER_MODEL_SIZE,
        "device": _get_device(),
        "has_word_timestamps": any("words" in seg for seg in segments),
        "timestamp_alignment": alignment_verification
    }
    
    # Add video metadata if provided
    if video_metadata:
        metadata["video"] = {
            "title": video_metadata.get("title"),
            "duration_seconds": video_metadata.get("duration_seconds"),
            "channel_name": video_metadata.get("channel_name"),
            "video_id": video_metadata.get("video_id")
        }
    
    structured_output = {
        "audio_file": str(audio_path),
        "language": detected_language,
        "language_probability": language_prob,
        "full_text": full_text,
        "segments": segments,
        "total_duration": round(actual_duration, 2),
        "num_segments": len(segments),
        "metadata": metadata
    }
    
    if chunk_info:
        structured_output["chunking"] = chunk_info
    
    return structured_output


def _chunk_audio_file(
    audio_path: Path,
    chunk_length_seconds: int,
    overlap_seconds: int = 15,
    actual_duration: Optional[float] = None
) -> List[Dict[str, Any]]:
    """
    Create chunks for long audio files with adaptive chunk sizing.
    
    Args:
        audio_path: Path to audio file
        chunk_length_seconds: Base length of each chunk in seconds
        overlap_seconds: Overlap between chunks in seconds (to avoid cutting words)
        actual_duration: Actual audio duration in seconds (if known, more accurate than metadata)
        
    Returns:
        List of chunk information dictionaries
    """
    try:
        if actual_duration is not None and actual_duration > 0:
            duration = actual_duration
            logger.debug(f"Using provided actual duration: {duration:.1f}s")
        else:
            audio_info = get_audio_info(audio_path)
            duration = audio_info.duration
        
        if duration is None or duration <= chunk_length_seconds:
            # No chunking needed
            return [{"start": 0.0, "end": duration or 0.0, "index": 0}]

        max_chunks = settings.WHISPER_MAX_CHUNKS
        estimated_chunks = duration / (chunk_length_seconds - overlap_seconds)
        
        if estimated_chunks > max_chunks:
            # Increase chunk size to keep within max_chunks limit
            adaptive_chunk_size = int((duration / max_chunks) + overlap_seconds)
            logger.info(
                f"File too long ({duration:.1f}s). "
                f"Adapting chunk size from {chunk_length_seconds}s to {adaptive_chunk_size}s "
                f"to limit chunks to ~{max_chunks}"
            )
            chunk_length_seconds = adaptive_chunk_size
        
        chunks = []
        current_start = 0.0
        chunk_index = 0
        
        while current_start < duration:
            chunk_end = min(current_start + chunk_length_seconds, duration)
            chunks.append({
                "start": round(current_start, 2),
                "end": round(chunk_end, 2),
                "index": chunk_index,
                "duration": round(chunk_end - current_start, 2)
            })

            next_start = chunk_end - overlap_seconds
            if next_start <= current_start:
                next_start = chunk_end
            if next_start >= duration:
                break
            
            current_start = next_start
            chunk_index += 1
            
            if chunk_index > max_chunks * 2:
                logger.warning(f"Chunking exceeded safety limit ({max_chunks * 2}). Stopping.")
                break
        
        logger.info(
            f"Audio file ({duration:.1f}s) split into {len(chunks)} chunks "
            f"of ~{chunk_length_seconds}s each (overlap: {overlap_seconds}s)"
        )
        
        return chunks
        
    except Exception as e:
        logger.warning(f"Could not determine audio duration: {str(e)}")
        return [{"start": 0.0, "end": None, "index": 0}]


def _transcribe_chunk(
    model: Any,
    audio_path: Path,
    audio_array: np.ndarray,
    sample_rate: int,
    start_time: float,
    end_time: Optional[float],
    chunk_index: int,
    total_chunks: int
) -> Dict[str, Any]:
    """
    Transcribe a single chunk of audio.
    
    Args:
        model: Loaded Whisper model
        audio_path: Path to audio file (for reference)
        audio_array: Full audio array loaded from file
        sample_rate: Sample rate of the audio
        start_time: Start time of chunk in seconds
        end_time: End time of chunk in seconds (None for last chunk)
        chunk_index: Index of this chunk
        total_chunks: Total number of chunks
        
    Returns:
        Transcription result for this chunk
    """
    logger.info(
        f"Transcribing chunk {chunk_index + 1}/{total_chunks} "
        f"({start_time:.1f}s - {end_time or 'end'}s)"
    )
    
    try:
        start_sample = int(start_time * sample_rate)
        end_sample = int(end_time * sample_rate) if end_time is not None else len(audio_array)
        audio_chunk = audio_array[start_sample:end_sample]
        device = _get_device()
        use_fp16 = (device == "cuda" and torch.cuda.is_available())
        # For Urdu/Hindi and other languages, condition_on_previous_text can cause repetition
        # Only use it for English and only if previous chunk ended properly
        use_condition = False
        if chunk_index > 0:
            # Only condition on previous text for English, and disable for Urdu/Hindi
            # This prevents word repetition issues
            detected_lang = getattr(_transcribe_chunk, '_last_language', 'en')
            if detected_lang in ['en']:  # Only for English
                use_condition = True
        
        transcribe_kwargs = {
            "fp16": use_fp16,
            "verbose": False,
            "beam_size": settings.WHISPER_BEAM_SIZE,
            "best_of": settings.WHISPER_BEST_OF,
            "temperature": settings.WHISPER_TEMPERATURE,
            "compression_ratio_threshold": settings.WHISPER_COMPRESSION_RATIO_THRESHOLD,
            "logprob_threshold": settings.WHISPER_LOGPROB_THRESHOLD,
            "condition_on_previous_text": use_condition,  # Disabled for Urdu/Hindi to prevent repetition
            "word_timestamps": True,  # Enable word-level timestamps
        }
        
        if device == "cpu":
            transcribe_kwargs["fp16"] = False
        
        with torch.no_grad():
            result = model.transcribe(audio_chunk, **transcribe_kwargs)
        
        if "segments" in result:
            for seg in result["segments"]:
                seg["start"] += start_time
                seg["end"] += start_time
        
        return result
        
    except Exception as e:
        logger.error(f"Error transcribing chunk {chunk_index + 1}: {str(e)}")
        raise


def _manage_memory():
    """Manage memory by clearing cache and running garbage collection."""
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    gc.collect()


def transcribe(
    audio_path: Path,
    enable_chunking: Optional[bool] = None,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    db: Optional[Any] = None,
    video_id: Optional[int] = None,
    video_metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Transcribe audio file using Whisper ASR.
    
    Supports both short and long audio files with automatic chunking.
    
    Args:
        audio_path: Path to audio file (WAV format recommended, 16kHz mono)
        enable_chunking: Whether to enable chunking for long files (auto-detect if None)
        progress_callback: Optional callback function(current_chunk, total_chunks)
        
    Returns:
        Structured transcription output with:
        - full_text: Complete transcribed text
        - segments: List of segments with timestamps and confidence
        - language: Detected language
        - metadata: Model and processing information
        
    Raises:
        FileNotFoundError: If audio file doesn't exist
        RuntimeError: If transcription fails
    """
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    logger.info(f"Starting transcription for: {audio_path.name}")
    
    model = _load_whisper_model()
    
    if enable_chunking is None:
        enable_chunking = settings.WHISPER_ENABLE_CHUNKING
    
    try:
        audio_info = get_audio_info(audio_path)
        metadata_duration = audio_info.duration

        logger.info("Loading audio file to determine actual duration...")
        audio_array = whisper.load_audio(str(audio_path))
        sample_rate = 16000
        actual_duration = len(audio_array) / sample_rate
        
        if actual_duration > 0:
            if metadata_duration and abs(actual_duration - metadata_duration) > 1.0:
                logger.info(
                    f"Audio duration mismatch: metadata={metadata_duration:.1f}s, "
                    f"actual={actual_duration:.1f}s. Using actual duration."
                )
            duration = actual_duration
        else:
            duration = metadata_duration
            logger.warning("Could not calculate actual duration, using metadata")
        
        should_chunk = (
            enable_chunking and
            duration is not None and
            duration > settings.WHISPER_LONG_FILE_THRESHOLD_SECONDS
        )
        
        if should_chunk:
            logger.info(
                f"Long audio file detected ({duration:.1f}s). "
                "Using chunking strategy."
            )

            chunks = _chunk_audio_file(
                audio_path,
                settings.WHISPER_CHUNK_LENGTH_SECONDS,
                overlap_seconds=settings.WHISPER_OVERLAP_SECONDS,
                actual_duration=duration
            )
            
            all_segments = []
            all_text_parts = []
            detected_language = None
            language_probs = {}
            
            for chunk_idx, chunk_info in enumerate(chunks):
                if progress_callback:
                    progress_callback(chunk_idx, len(chunks))

                chunk_result = _transcribe_chunk(
                    model,
                    audio_path,
                    audio_array,
                    sample_rate,
                    chunk_info["start"],
                    chunk_info["end"],
                    chunk_info["index"],
                    len(chunks)
                )
                
                # Collect segments and text
                if "segments" in chunk_result:
                    all_segments.extend(chunk_result["segments"])
                if "text" in chunk_result:
                    all_text_parts.append(chunk_result["text"].strip())
                
                # Store language info from first chunk
                if chunk_idx == 0:
                    detected_language = chunk_result.get("language", "unknown")
                    language_probs = chunk_result.get("language_probs", {})
                    # Store for use in next chunk transcription
                    _transcribe_chunk._last_language = detected_language
                else:
                    # Update language if detected in later chunks
                    chunk_lang = chunk_result.get("language", detected_language)
                    if chunk_lang != detected_language:
                        _transcribe_chunk._last_language = chunk_lang
                
                # Memory management between chunks
                if chunk_idx < len(chunks) - 1: 
                    _manage_memory()
            
            # Clear audio array from memory
            del audio_array
            _manage_memory()
            
            # Combine results
            combined_result = {
                "text": " ".join(all_text_parts),
                "segments": all_segments,
                "language": detected_language or "unknown",
                "language_probs": language_probs,
                "duration": duration
            }
            
            # Final progress callback
            if progress_callback:
                progress_callback(len(chunks), len(chunks))
            
            # Structure output with chunking info
            return _structure_transcription_output(
                combined_result,
                audio_path,
                chunk_info={
                    "enabled": True,
                    "num_chunks": len(chunks),
                    "chunk_length_seconds": settings.WHISPER_CHUNK_LENGTH_SECONDS,
                    "total_duration": duration
                },
                video_metadata=video_metadata
            )
        else:
            # Single transcription for short files
            logger.info(f"Short audio file ({duration:.1f}s). Transcribing in single pass.")
            
            # Get device for fp16 optimization
            device = _get_device()
            use_fp16 = (device == "cuda" and torch.cuda.is_available())

            # CPU Optimization: Prepare transcribe parameters
            # For Urdu/Hindi, disable condition_on_previous_text to prevent repetition
            detected_lang = None
            if video_metadata:
                # Try to detect language from metadata or use default
                detected_lang = video_metadata.get("language", "en")
            
            transcribe_kwargs = {
                "fp16": use_fp16,
                "verbose": False,
                "beam_size": settings.WHISPER_BEAM_SIZE,
                "best_of": settings.WHISPER_BEST_OF,
                "temperature": settings.WHISPER_TEMPERATURE,
                "compression_ratio_threshold": settings.WHISPER_COMPRESSION_RATIO_THRESHOLD,
                "logprob_threshold": settings.WHISPER_LOGPROB_THRESHOLD,
                "condition_on_previous_text": False,  # Disabled to prevent word repetition
                "word_timestamps": True,  # Enable word-level timestamps
            }
            
            # CPU Optimization: Disable fp16 on CPU (not supported, causes slowdown)
            if device == "cpu":
                transcribe_kwargs["fp16"] = False
            
            # Use audio array if already loaded, otherwise load from file
            if 'audio_array' in locals():

                with torch.no_grad():
                    result = model.transcribe(audio_array, **transcribe_kwargs)
                # Clean up audio array
                del audio_array
            else:
                # Load from file (shouldn't happen, but safety fallback)
                with torch.no_grad():
                    result = model.transcribe(str(audio_path), **transcribe_kwargs)
            
            # Structure and return output
            structured_output = _structure_transcription_output(result, audio_path, video_metadata=video_metadata)
            
            # Save transcripts to database if db session and video_id provided
            if db and video_id:
                from app.db.models import YouTubeTranscript, YouTubeVideo, YouTubeEmbedding
                segments = structured_output.get("segments", [])

                # Delete embeddings first (foreign key constraint)
                db.query(YouTubeEmbedding).filter(YouTubeEmbedding.video_id == video_id).delete()
                # Then delete transcripts
                db.query(YouTubeTranscript).filter(YouTubeTranscript.video_id == video_id).delete()
                
                for idx, segment in enumerate(segments):
                    transcript = YouTubeTranscript(
                        video_id=video_id,
                        segment_index=idx,
                        segment_text=segment.get("text", ""),
                        segment_length=len(segment.get("text", "")),
                        start_time=float(segment.get("start", 0.0)),
                        end_time=float(segment.get("end", 0.0)),
                        duration=float(segment.get("end", 0.0) - segment.get("start", 0.0)),
                        confidence_score=segment.get("confidence"),
                        no_speech_prob=segment.get("no_speech_prob"),
                        compression_ratio=segment.get("compression_ratio")
                    )
                    db.add(transcript)
                
                db.commit()
                
                video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
                if video:
                    video.total_segments = len(segments)
                    video.is_transcribed = True
                    video.transcription_model = structured_output.get("metadata", {}).get("model_size", "base")
                    avg_confidence = sum(s.get("confidence", 0) for s in segments) / len(segments) if segments else None
                    video.transcription_accuracy = avg_confidence
                    video.transcription_file_path = str(audio_path)
                    video.transcribed_at = datetime.utcnow()
                    db.commit()
                
                logger.info(f"Saved {len(segments)} transcript segments to database")
            
            return structured_output
            
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        raise RuntimeError(f"Transcription failed: {str(e)}") from e
    
    finally:
        _manage_memory()


def get_model_info() -> Dict[str, Any]:
    """
    Get information about the loaded Whisper model.
    
    Returns:
        Dictionary with model information
    """
    info = {
        "loaded": _model_loaded,
        "model_size": settings.WHISPER_MODEL_SIZE,
        "device": _get_device(),
        "model_path": str(settings.whisper_model_path),
    }
    
    if torch.cuda.is_available():
        info["cuda_available"] = True
        if _model_loaded:
            info["gpu_memory_mb"] = round(
                torch.cuda.memory_allocated() / (1024 * 1024), 2
            )
    else:
        info["cuda_available"] = False
    
    return info


def clear_model_cache():
    """
    Clear the cached Whisper model from memory.
    Useful for freeing memory or reloading the model.
    """
    global _whisper_model, _model_loaded
    
    with _model_lock:
        if _whisper_model is not None:
            del _whisper_model
            _whisper_model = None
            _model_loaded = False
        
        _manage_memory()
        logger.info("Whisper model cache cleared")
