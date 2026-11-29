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

os.environ["TTS_HOME"] = str(settings.MODELS_DIR / "tts")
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

from app.ml.speech.tts_melo import get_melo_tts

@router.get("/speakers")
async def get_available_speakers():
    """Get list of available speakers/voices for the TTS model"""
    try:
        tts = get_melo_tts()
        speakers = tts.get_speakers(language="EN")
        
        return {
            "status": "success",
            "speakers": speakers,
            "count": len(speakers),
            "is_multi_speaker": True
        }
    except Exception as e:
        logger.error(f"Failed to get speakers: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get speakers: {str(e)}") from e


@router.post("/synthesize")
async def synthesize_speech(payload: dict):
    try:
        text = (payload or {}).get("text", "").strip()
        language = (payload or {}).get("language", "EN")
        speaker_idx = (payload or {}).get("speaker_idx", None)
        speed = (payload or {}).get("speed", 1.0)
        
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        # Basic cleaning
        if len(text) > 1000:
            text = text[:1000] # Limit length for now
            
        tts = get_melo_tts()
        
        out_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
        
        try:
            tts.synthesize(
                text=text,
                output_path=str(out_path),
                speaker_id=int(speaker_idx) if speaker_idx is not None else None,
                speed=float(speed),
                language=language
            )
            
            # Check file header to determine actual format
            with open(out_path, "rb") as f:
                header = f.read(3)
            
            # MP3 files usually start with FF F3, FF FB, or ID3
            if header.startswith(b'\xff\xf3') or header.startswith(b'\xff\xfb') or header.startswith(b'ID3'):
                media_type = "audio/mpeg"
                filename = "speech.mp3"
            else:
                media_type = "audio/wav"
                filename = "speech.wav"
                
            from fastapi.responses import FileResponse
            return FileResponse(
                path=out_path, 
                media_type=media_type, 
                filename=filename
            )
            
        except Exception as e:
            logger.error(f"TTS Synthesis failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=str(e))