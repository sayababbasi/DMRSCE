from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi import Depends
from fastapi import Header
from pathlib import Path
import shutil
import base64
import uuid
from typing import Optional

from app.core.config import get_settings
from app.core.utils import get_logger
from app.ml.speech.whisper_infer import transcribe as whisper_transcribe
from app.ml.youtube.audio_extractor import extract_wav

router = APIRouter(prefix="/api/speech", tags=["speech"])
settings = get_settings()
logger = get_logger(__name__)

TEMP_DIR = settings.UPLOAD_DIR / "temp" / "speech"
TEMP_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    authorization: Optional[str] = Header(None)
):
    try:
        # Save uploaded audio to temp
        file_ext = Path(audio.filename).suffix or ".webm"
        raw_path = TEMP_DIR / f"{uuid.uuid4().hex}{file_ext}"
        with raw_path.open("wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        # Convert to wav (16k mono)
        wav_path = TEMP_DIR / f"{raw_path.stem}.wav"
        try:
            extract_wav(raw_path, wav_path, sample_rate=16000, normalize=False)
        except Exception as e:
            logger.warning(f"WAV conversion failed, using raw audio: {e}")
            wav_path = raw_path

        # Transcribe via Whisper wrapper (no DB write)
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


# Simple TTS using Coqui TTS if available locally
try:
    from TTS.api import TTS as TTSApi
    _tts_model = None
except Exception:
    TTSApi = None
    _tts_model = None


def _get_tts_model():
    global _tts_model
    if _tts_model is not None:
        return _tts_model
    if TTSApi is None:
        raise RuntimeError("Coqui TTS not available. Please install models for offline use.")
    # Try to load from local path if provided; otherwise fallback to a lightweight default
    # Note: Downloading from internet is not recommended for offline mode
    try:
        if settings.tts_model_path and Path(settings.tts_model_path).exists():
            _tts_model = TTSApi(model_path=str(settings.tts_model_path))
        else:
            # Fallback to a small pretrained English model name (requires prior local cache)
            _tts_model = TTSApi(model_name="tts_models/en/ljspeech/tacotron2-DDC")
        return _tts_model
    except Exception as e:
        raise RuntimeError(f"Failed to load TTS model: {e}")


@router.post("/synthesize")
async def synthesize_speech(payload: dict):
    try:
        text = (payload or {}).get("text", "").strip()
        voice = (payload or {}).get("voice")
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        tts = _get_tts_model()
        out_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
        # Coqui API
        try:
            tts.tts_to_file(text=text, file_path=str(out_path))
        except Exception as e:
            raise RuntimeError(f"TTS synthesis failed: {e}")

        # Return as data URL (to avoid static hosting setup)
        audio_bytes = out_path.read_bytes()
        b64 = base64.b64encode(audio_bytes).decode("utf-8")
        data_url = f"data:audio/wav;base64,{b64}"

        return {
            "status": "success",
            "audio": data_url,
            "audio_format": "wav"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("TTS synthesis failed")
        raise HTTPException(status_code=500, detail=str(e)) from e
