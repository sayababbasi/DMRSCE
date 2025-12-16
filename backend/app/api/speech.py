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

# TTS Implementation - Coqui TTS Tacotron2 (Cross-Platform, CPU-Efficient, No espeak)
try:
    from TTS.api import TTS
    _tts_model = None
except ImportError:
    TTS = None
    _tts_model = None

_tts_cache: Dict[str, str] = {}
_tts_cache_max_size = 50

def _get_tts_model():
    """Lazily load Tacotron2 TTS model - cross-platform, no espeak needed
    
    Uses: tts_models/en/ljspeech/tacotron2-DDC
    - CPU-efficient (~80MB model)
    - No espeak dependency (unlike VITS)
    - Works on Windows/Linux/Mac
    - Good quality English voice
    - Handles Roman Urdu with English pronunciation
    """
    global _tts_model
    
    if TTS is None:
        raise RuntimeError("Coqui TTS not available. Please install: pip install TTS")

    if _tts_model is not None:
        return _tts_model

    try:
        logger.info("Initializing Tacotron2 TTS model...")
        
        # Ensure TTS_HOME is set
        if "TTS_HOME" not in os.environ:
             os.environ["TTS_HOME"] = str(settings.MODELS_DIR)
        
        # Use Tacotron2-DDC model - NO espeak needed!
        # This model is lightweight, fast, and works everywhere
        model_name = "tts_models/en/ljspeech/tacotron2-DDC"
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading model: {model_name} on {device}")
        
        # Download and load model
        _tts_model = TTS(model_name=model_name, progress_bar=False, gpu=(device == "cuda"))
        
        logger.info("✅ Tacotron2 TTS model loaded successfully")
        gc.collect()
        return _tts_model
            
    except Exception as e:
        logger.error(f"TTS model loading failed: {e}", exc_info=True)
        raise RuntimeError(f"Failed to load TTS model: {str(e)}") from e


def _clean_text_for_tts(text: str) -> str:
    """Clean text for TTS - remove Urdu Unicode and special characters
    
    Tacotron2 is trained on English (LJSpeech) so:
    - Keep: English letters, numbers, punctuation
    - Remove: Urdu Unicode characters (ا و ر etc.)
    - Keep: Roman Urdu (written in English alphabet)
    """
    import re
    
    # Basic cleaning
    cleaned = text.strip()
    
    # Remove Urdu Unicode characters (Arabic script range)
    # This prevents "[!] Character 'X' not found in vocabulary" warnings
    # Urdu Unicode ranges: 0600-06FF, 0750-077F, FB50-FDFF, FE70-FEFF
    cleaned = re.sub(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]+', '', cleaned)
    
    # Remove markdown formatting characters that cause issues
    cleaned = re.sub(r'[*_~`]', '', cleaned)
    
    # Normalize whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)
    
    return cleaned.strip()


@router.get("/speakers")
async def get_available_speakers():
    """Get list of available speakers (Tacotron2 is single speaker)"""
    return {
        "status": "success",
        "speakers": [{"id": 0, "name": "LJSpeech (English)"}],
        "count": 1,
        "is_multi_speaker": False,
        "model": "Tacotron2-DDC"
    }


@router.post("/synthesize")
async def synthesize_speech(payload: dict):
    try:
        text = (payload or {}).get("text", "").strip()
        
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        tts = _get_tts_model()
        
        cleaned_text = _clean_text_for_tts(text)
        if not cleaned_text:
             raise HTTPException(status_code=400, detail="Text is empty after cleaning")

        cache_key = f"tacotron2_{cleaned_text[:100]}"
        if cache_key in _tts_cache:
            return {
                "status": "success",
                "audio": _tts_cache[cache_key],
                "audio_format": "wav",
                "cached": True
            }

        out_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
        
        try:
            # Synthesize with Tacotron2
            tts.tts_to_file(text=cleaned_text, file_path=str(out_path))
                
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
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
            "engine": "Tacotron2-DDC"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("TTS synthesis failed")
        raise HTTPException(status_code=500, detail=str(e)) from e