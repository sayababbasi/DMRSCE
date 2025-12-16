from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Header
from pathlib import Path
import shutil
import base64
import uuid
import os
import gc
import multiprocessing
from typing import Optional, Dict

os.environ["COQUI_TOS_AGREED"] = "1"

from app.core.config import get_settings
from app.core.utils import get_logger
from app.ml.speech.whisper_infer import transcribe as whisper_transcribe
from app.ml.youtube.audio_extractor import extract_wav

router = APIRouter(prefix="/api/speech", tags=["speech"])
settings = get_settings()

# FIX: Coqui TTS adds 'tts/' prefix automatically, so point to MODELS_DIR directly
# This prevents duplicate: models/tts/tts/tts_models--xxx
os.environ["TTS_HOME"] = str(settings.MODELS_DIR)
settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
(settings.MODELS_DIR / "tts").mkdir(parents=True, exist_ok=True)
logger = get_logger(__name__)

USE_CPU_OPTIMIZED_MODEL = os.getenv("TTS_USE_CPU_OPTIMIZED", "true").lower() == "true"

try:
    import torch
    HAS_GPU = torch.cuda.is_available()
    if not HAS_GPU:
        cpu_count = multiprocessing.cpu_count()
        torch.set_num_threads(min(cpu_count, 6))
        torch.set_num_interop_threads(min(cpu_count, 6))
        if hasattr(torch.backends, 'mkldnn'):
            torch.backends.mkldnn.enabled = True
        logger.info(f"CPU mode: Using {min(cpu_count, 6)} threads for PyTorch")
except ImportError:
    HAS_GPU = False

TEMP_DIR = settings.UPLOAD_DIR / "temp" / "speech"
TEMP_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    authorization: Optional[str] = Header(None)
):
    try:
        import whisper
        import torch
        import librosa
        
        file_ext = Path(audio.filename).suffix or ".webm"
        raw_path = TEMP_DIR / f"{uuid.uuid4().hex}{file_ext}"
        with raw_path.open("wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        wav_path = TEMP_DIR / f"{raw_path.stem}.wav"
        try:
            extract_wav(raw_path, wav_path, sample_rate=16000, normalize=False)
        except Exception as e:
            logger.warning(f"WAV conversion failed, using raw audio: {e}")
            wav_path = raw_path

        try:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model_size = "base"
            
            whisper_dir = settings.MODELS_DIR / "whisper"
            base_model_path = whisper_dir / "base.pt"
            
            if base_model_path.exists():
                logger.info(f"Using existing base model from {base_model_path} for fast transcription")
                model = whisper.load_model(str(base_model_path), device=device)
            else:
                logger.info(f"Base model not found locally, downloading tiny model for fast transcription")
                model_size = "tiny"
                model = whisper.load_model("tiny", device=device, download_root=str(whisper_dir))
            
            audio_array, sr = librosa.load(str(wav_path), sr=16000)
            
            result = model.transcribe(
                audio_array,
                fp16=(device == "cuda"),
                verbose=False,
                beam_size=1,
                best_of=1,
                temperature=0.0,
                condition_on_previous_text=False,
                word_timestamps=False
            )
            
            text = result.get("text", "").strip()
            language = result.get("language", "en")
            
            return {
                "status": "success",
                "text": text,
                "language": language,
                "segments_count": 0,
                "model_used": model_size
            }
        except Exception as fast_error:
            logger.warning(f"Fast transcription failed: {fast_error}, falling back to standard whisper_transcribe")
            result = whisper_transcribe(audio_path=wav_path, db=None, video_id=None, video_metadata=None)
            segments = result.get("segments", []) if isinstance(result, dict) else []
            text = result.get("text") if isinstance(result, dict) else None
            if not text and segments:
                text = " ".join(s.get("text", "").strip() for s in segments if s.get("text"))
            language = result.get("language") if isinstance(result, dict) else None

            return {
                "status": "success",
                "text": text or "",
                "language": language,
                "segments_count": len(segments)
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Speech transcription failed")
        raise HTTPException(status_code=500, detail=str(e)) from e

# TTS Implementation - pyttsx3 (Offline, CPU-Optimized, Zero Dependencies)
try:
    import pyttsx3
    _tts_engine = None
except ImportError:
    pyttsx3 = None
    _tts_engine = None

_tts_cache: Dict[str, str] = {}
_tts_cache_max_size = 50

def _get_tts_engine():
    """Create a fresh pyttsx3 engine - uses Windows native SAPI5 voices
    
    NOTE: We create a fresh engine each time to avoid hang issues
    between successive calls. pyttsx3 engines can get stuck after runAndWait()
    """
    
    if pyttsx3 is None:
        raise RuntimeError("pyttsx3 not available. Please install: pip install pyttsx3")

    try:
        logger.info("Creating fresh pyttsx3 engine instance...")
        
        # Create NEW engine each time (avoids hang issues)
        engine = pyttsx3.init()
        
        # Configure voice settings for best quality and clarity
        voices = engine.getProperty('voices')
        
        # Try to use Microsoft David (clear male voice) or Zira (clear female voice)
        english_voice = None
        for voice in voices:
            if "David" in voice.name or "Zira" in voice.name:
                english_voice = voice
                logger.info(f"Selected voice: {voice.name}")
                break
        
        if english_voice:
            engine.setProperty('voice', english_voice.id)
        else:
            # Fallback to first available voice
            if voices:
                engine.setProperty('voice', voices[0].id)
                logger.info(f"Using default voice: {voices[0].name}")
        
        # Set speech rate (words per minute) - 200 is normal, 150 is slower/clearer
        engine.setProperty('rate', 150)  # Slower for maximum clarity
        
        # Set volume (0.0 to 1.0)
        engine.setProperty('volume', 1.0)
        
        logger.info("pyttsx3 TTS engine initialized successfully")
        return engine
            
    except Exception as e:
        logger.error(f"TTS engine initialization failed: {e}", exc_info=True)
        raise RuntimeError(f"Failed to initialize TTS engine: {str(e)}") from e


def _clean_text_for_tts(text: str) -> str:
    import re
    # Basic cleaning for English
    cleaned = text.strip()
    # Normalize whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()


@router.get("/speakers")
async def get_available_speakers():
    """Get list of available Windows SAPI5 voices"""
    try:
        engine = _get_tts_engine()
        voices = engine.getProperty('voices')
        
        speakers_list = []
        for idx, voice in enumerate(voices):
            speakers_list.append({
                "id": idx,
                "name": voice.name,
                "languages": getattr(voice, 'languages', []),
            })
        
        return {
            "status": "success",
            "speakers": speakers_list,
            "count": len(speakers_list),
            "is_multi_speaker": len(speakers_list) > 1,
            "engine": "pyttsx3 (Windows SAPI5)"
        }
    except Exception as e:
        logger.error(f"Failed to get speakers: {e}")
        return {
            "status": "success",
            "speakers": [{"id": 0, "name": "Default"}],
            "count": 1,
            "is_multi_speaker": False
        }


@router.post("/synthesize")
async def synthesize_speech(payload: dict):
    try:
        text = (payload or {}).get("text", "").strip()
        
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        engine = _get_tts_engine()
        
        cleaned_text = _clean_text_for_tts(text)
        if not cleaned_text:
             raise HTTPException(status_code=400, detail="Text is empty after cleaning")

        cache_key = f"pyttsx3_{cleaned_text[:100]}"
        if cache_key in _tts_cache:
            return {
                "status": "success",
                "audio": _tts_cache[cache_key],
                "audio_format": "wav",
                "cached": True
            }

        out_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
        
        try:
            # Simple synthesis to file using pyttsx3
            # IMPORTANT: Create fresh queue for each synthesis to prevent hang
            engine.save_to_file(cleaned_text, str(out_path))
            engine.runAndWait()
            
            # Stop the engine to prevent hang on next call
            engine.stop()
            
            # Verify file was created
            if not out_path.exists() or out_path.stat().st_size == 0:
                raise RuntimeError("Failed to generate audio file")
            
            # Clean up engine completely
            del engine
                
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            # Try to stop and cleanup engine on error too
            try:
                engine.stop()
                del engine
            except:
                pass
            raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

        audio_bytes = out_path.read_bytes()
        b64 = base64.b64encode(audio_bytes).decode("utf-8")
        data_url = f"data:audio/wav;base64,{b64}"

        if len(_tts_cache) >= _tts_cache_max_size:
            oldest_key = next(iter(_tts_cache))
            del _tts_cache[oldest_key]
        _tts_cache[cache_key] = data_url

        # Clean up temp file
        try:
            out_path.unlink()
        except:
            pass

        return {
            "status": "success",
            "audio": data_url,
            "audio_format": "wav",
            "cached": False,
            "engine": "pyttsx3"  # Indicate which TTS engine was used
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("TTS synthesis failed")
        raise HTTPException(status_code=500, detail=str(e)) from e