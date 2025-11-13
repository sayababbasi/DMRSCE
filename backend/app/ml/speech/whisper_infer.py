import gc
import threading
import os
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

# Thread-safe model caching
_model_lock = threading.Lock()
_whisper_model: Optional[Any] = None
_model_loaded = False


def _get_device() -> str:
    """Get the appropriate device for Whisper (CPU or CUDA)."""
    device = settings.WHISPER_DEVICE.lower()
    
    # Auto-detect CUDA if available and device is set to auto/cuda
    if device in ("auto", "cuda") and torch.cuda.is_available():
        logger.info("Using CUDA device for Whisper")
        return "cuda"
    
    logger.info("Using CPU device for Whisper")
    return "cpu"


def _clean_whisper_cache(model_size: str):
    """
    Clean corrupt/incomplete model files from Whisper's default cache location.
    
    Args:
        model_size: Model size (e.g., 'small', 'base')
    """
    try:
        # Whisper's default cache location
        cache_dir = Path.home() / ".cache" / "whisper"
        cache_file = cache_dir / f"{model_size}.pt"
        
        if cache_file.exists():
            file_size_mb = cache_file.stat().st_size / (1024 * 1024)
            expected_sizes = {
                "tiny": 39, "base": 74, "small": 244, 
                "medium": 769, "large": 1550, "large-v2": 1550
            }
            expected_size = expected_sizes.get(model_size, 0)
            
            # If file is too small, it's likely corrupt/incomplete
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
        
        # Clean any corrupt files from Whisper's default cache
        _clean_whisper_cache(model_size)
        
        # Check for model file in different possible locations
        # Priority: 1) Direct .pt file, 2) In whisper directory, 3) Download
        model_file_path = None
        download_root = None
        
        # Check 1: Model file directly in whisper parent directory (models/whisper/small.pt)
        possible_model_file = model_path.parent / f"{model_size}.pt"
        if possible_model_file.exists():
            model_file_path = str(possible_model_file)
            logger.info(f"Found model file at: {model_file_path}")
        # Check 2: Model file in whisper-small directory (models/whisper/whisper-small/small.pt)
        elif model_path.exists() and model_path.is_dir():
            model_file_in_dir = model_path / f"{model_size}.pt"
            if model_file_in_dir.exists():
                model_file_path = str(model_file_in_dir)
                logger.info(f"Found model file at: {model_file_path}")
            else:
                # whisper-small folder contains HuggingFace format, not OpenAI Whisper format
                # We need .pt file, so use parent directory as download root
                download_root = str(model_path.parent)
                logger.info(
                    f"whisper-small folder found but it contains HuggingFace format (not OpenAI Whisper .pt format). "
                    f"Will download OpenAI Whisper model to: {download_root}"
                )
        else:
            # Model directory doesn't exist, will download to parent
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
            # Load model - if we have direct file path, use it; otherwise use download_root
            if model_file_path:
                # Validate file before loading
                model_file = Path(model_file_path)
                if not model_file.exists():
                    logger.warning(f"Model file not found: {model_file_path}, will download")
                    model_file_path = None
                else:
                    # Check file size (small.pt should be ~244MB)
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
                        # Delete corrupt/incomplete file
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
                    # Direct file path - load from file
                    _whisper_model = whisper.load_model(
                        model_file_path,
                        device=device,
                    )
                    logger.info(f"Model loaded successfully from local file: {model_file_path}")
                except (RuntimeError, OSError, ValueError) as load_error:
                    # File might be corrupt
                    error_msg = str(load_error).lower()
                    if "zip archive" in error_msg or "corrupt" in error_msg or "failed reading" in error_msg:
                        logger.error(
                            f"Model file appears to be corrupt: {model_file_path}\n"
                            f"Error: {load_error}\n"
                            "Will attempt to download a fresh copy."
                        )
                        # Try to delete corrupt file
                        try:
                            Path(model_file_path).unlink()
                            logger.info(f"Deleted corrupt model file: {model_file_path}")
                        except Exception:
                            pass
                        # Fall back to download
                        model_file_path = None
                    else:
                        raise
            
            if not model_file_path:
                # Use download_root - Whisper will look for {download_root}/{model_size}.pt
                logger.info(f"Downloading/loading model from: {download_root or 'default location'}")
                logger.info("Note: This may take several minutes depending on your internet speed.")
                logger.info("Model size: ~244MB for 'small' model")
                
                try:
                    _whisper_model = whisper.load_model(
                        model_size,
                        device=device,
                        download_root=download_root,
                    )
                    if download_root:
                        logger.info(f"Model successfully downloaded/loaded to: {download_root}")
                except (OSError, IOError, Exception) as download_error:
                    error_msg = str(download_error).lower()
                    if "getaddrinfo" in error_msg or "network" in error_msg or "connection" in error_msg:
                        logger.error(
                            f"Network error during download: {download_error}\n"
                            "Please check your internet connection and try again."
                        )
                        raise RuntimeError(
                            f"Model download failed due to network error: {download_error}\n"
                            "Please ensure you have a stable internet connection and try again."
                        ) from download_error
                    else:
                        raise
            
            _model_loaded = True
            logger.info("Whisper model loaded successfully")
            
            # Log model memory usage if on CUDA
            if device == "cuda" and torch.cuda.is_available():
                memory_mb = torch.cuda.memory_allocated() / (1024 * 1024)
                logger.info(f"Model GPU memory usage: {memory_mb:.2f} MB")
            
            return _whisper_model
            
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {str(e)}")
            _model_loaded = False
            raise RuntimeError(f"Whisper model loading failed: {str(e)}") from e


def _structure_transcription_output(
    raw_result: Dict[str, Any],
    audio_path: Path,
    chunk_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Structure Whisper transcription output into a consistent JSON format.
    
    Args:
        raw_result: Raw Whisper transcription result
        audio_path: Path to the audio file
        chunk_info: Optional information about chunking if used
        
    Returns:
        Structured transcription output with text, timestamps, confidence
    """
    # Extract segments with timestamps and confidence
    segments = []
    if "segments" in raw_result:
        for seg in raw_result["segments"]:
            segment_data = {
                "id": seg.get("id", len(segments)),
                "start": round(seg.get("start", 0.0), 2),
                "end": round(seg.get("end", 0.0), 2),
                "text": seg.get("text", "").strip(),
                "no_speech_prob": round(seg.get("no_speech_prob", 0.0), 4),
                "compression_ratio": round(seg.get("compression_ratio", 0.0), 4),
                "avg_logprob": round(seg.get("avg_logprob", 0.0), 4),
            }
            # Calculate confidence from average log probability
            # Higher logprob = higher confidence
            confidence = min(max((segment_data["avg_logprob"] + 1.0) / 1.0, 0.0), 1.0)
            segment_data["confidence"] = round(confidence, 4)
            segments.append(segment_data)
    
    # Combine all text
    full_text = raw_result.get("text", "").strip()
    
    # Get language info
    language = raw_result.get("language", "unknown")
    language_prob = round(raw_result.get("language_probs", {}).get(language, 0.0), 4)
    
    # Structure the output
    structured_output = {
        "audio_file": str(audio_path),
        "language": language,
        "language_probability": language_prob,
        "full_text": full_text,
        "segments": segments,
        "total_duration": round(raw_result.get("duration", 0.0), 2),
        "num_segments": len(segments),
        "metadata": {
            "model_size": settings.WHISPER_MODEL_SIZE,
            "device": _get_device(),
        }
    }
    
    # Add chunking info if available
    if chunk_info:
        structured_output["chunking"] = chunk_info
    
    return structured_output


def _chunk_audio_file(
    audio_path: Path,
    chunk_length_seconds: int,
    overlap_seconds: int = 15
) -> List[Dict[str, Any]]:
    """
    Create chunks for long audio files with adaptive chunk sizing.
    
    Args:
        audio_path: Path to audio file
        chunk_length_seconds: Base length of each chunk in seconds
        overlap_seconds: Overlap between chunks in seconds (to avoid cutting words)
        
    Returns:
        List of chunk information dictionaries
    """
    try:
        audio_info = get_audio_info(audio_path)
        duration = audio_info.duration
        
        if duration is None or duration <= chunk_length_seconds:
            # No chunking needed
            return [{"start": 0.0, "end": duration or 0.0, "index": 0}]
        
        # Adaptive chunk sizing: increase chunk size for very long files
        # This reduces the number of chunks and improves efficiency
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
            
            # Move to next chunk with overlap
            # Ensure we don't go backwards or exceed duration
            next_start = chunk_end - overlap_seconds
            if next_start <= current_start:
                # Overlap is too large or chunk is too small, move forward
                next_start = chunk_end
            if next_start >= duration:
                break
            
            current_start = next_start
            chunk_index += 1
            
            # Safety limit: prevent infinite loops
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
        # Return single chunk covering entire file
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
        # Calculate sample indices for the chunk
        start_sample = int(start_time * sample_rate)
        end_sample = int(end_time * sample_rate) if end_time is not None else len(audio_array)
        
        # Extract chunk from audio array
        audio_chunk = audio_array[start_sample:end_sample]
        
        # Transcribe the chunk
        result = model.transcribe(
            audio_chunk,
            fp16=False,
            verbose=False,
            condition_on_previous_text=(chunk_index > 0)  # Use previous context for subsequent chunks
        )
        
        # Adjust timestamps to be relative to original audio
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
    progress_callback: Optional[Callable[[int, int], None]] = None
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
    
    # Load model (lazy loading with caching)
    model = _load_whisper_model()
    
    # Determine if chunking is needed
    if enable_chunking is None:
        enable_chunking = settings.WHISPER_ENABLE_CHUNKING
    
    try:
        # Get audio info to determine if chunking is needed
        audio_info = get_audio_info(audio_path)
        duration = audio_info.duration
        
        # Check if file is long enough to require chunking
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
            
            # Load audio once for all chunks
            logger.info("Loading audio file for chunking...")
            audio_array = whisper.load_audio(str(audio_path))
            # Whisper always resamples to 16kHz internally
            sample_rate = 16000
            
            # Create chunks with adaptive sizing
            chunks = _chunk_audio_file(
                audio_path,
                settings.WHISPER_CHUNK_LENGTH_SECONDS,
                overlap_seconds=settings.WHISPER_OVERLAP_SECONDS
            )
            
            # Transcribe each chunk
            all_segments = []
            all_text_parts = []
            detected_language = None
            language_probs = {}
            
            for chunk_idx, chunk_info in enumerate(chunks):
                # Call progress callback if provided
                if progress_callback:
                    progress_callback(chunk_idx, len(chunks))
                
                # Transcribe chunk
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
                
                # Memory management between chunks
                if chunk_idx < len(chunks) - 1:  # Don't clear on last chunk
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
                }
            )
        else:
            # Single transcription for short files
            logger.info("Transcribing audio file (single pass)")
            
            result = model.transcribe(
                str(audio_path),
                fp16=False,
                verbose=False
            )
            
            # Structure and return output
            return _structure_transcription_output(result, audio_path)
            
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        raise RuntimeError(f"Transcription failed: {str(e)}") from e
    
    finally:
        # Clean up memory after transcription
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
