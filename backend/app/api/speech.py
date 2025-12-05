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

try:
    from TTS.api import TTS as TTSApi
    from TTS.utils.synthesizer import Synthesizer
    import json
    _tts_model = None
except Exception:
    TTSApi = None
    Synthesizer = None
    json = None
    _tts_model = None


def _get_tts_model():
    global _tts_model
    
    if TTSApi is None:
        raise RuntimeError("Coqui TTS not available. Please install models for offline use.")

    if _tts_model is not None:
        return _tts_model

    try:
        logger.info("Loading local TTS model (online model disabled)")
        
        tts_path = getattr(settings, 'tts_model_path', None)
        
        if not tts_path:
            raise RuntimeError(
                "TTS model path not configured. Please set tts_model_path in settings. "
                "Local model is required - online model download is disabled."
            )
        
        model_path = Path(tts_path)
        model_path = model_path.resolve()
        
        if not model_path.exists():
            raise FileNotFoundError(
                f"Local TTS model not found at: {model_path}\n"
                f"Please ensure the model is downloaded and placed at this location.\n"
                f"Required files: config.json, model_file.pth (or *.pth files)"
            )
        
        if not model_path.is_dir():
            raise ValueError(
                f"TTS model path is not a directory: {model_path}\n"
                f"Expected a directory containing config.json and model files."
            )
        
        config_path = model_path / "config.json"
        model_files = list(model_path.glob("*.pth"))
        
        if not config_path.exists():
            raise FileNotFoundError(
                f"TTS model config.json not found at: {config_path}\n"
                f"Please ensure the model directory contains config.json file."
            )
        
        if not model_files:
            raise FileNotFoundError(
                f"No .pth model files found in: {model_path}\n"
                f"Please ensure the model directory contains .pth model file(s)."
            )
        
        abs_model_path = model_path.resolve().absolute()
        abs_model_path_str = str(abs_model_path)
        
        config_path_abs = abs_model_path / "config.json"
        if not config_path_abs.exists():
            raise FileNotFoundError(
                f"config.json not found at: {config_path_abs}\n"
                f"Model directory: {abs_model_path_str}"
            )
        
        logger.info(f"Loading TTS model from local path: {abs_model_path_str}")
        logger.info(f"Config file: {config_path_abs}")
        logger.info(f"Found {len(model_files)} model file(s): {[f.name for f in model_files]}")
        
        try:
            logger.debug(f"Attempting to load TTS model from: {abs_model_path_str}")
            logger.debug(f"Config file exists: {config_path_abs.exists()}")
            logger.debug(f"Model files: {[str(f) for f in model_files]}")
            
            checkpoint_path = str(model_files[0].absolute())
            config_path_str = str(config_path_abs.absolute())
            
            if not os.path.exists(checkpoint_path):
                raise FileNotFoundError(f"Model checkpoint not found: {checkpoint_path}")
            
            if not os.path.exists(config_path_str):
                raise FileNotFoundError(f"Config file not found: {config_path_str}")
            
            logger.info(f"Loading TTS model:")
            logger.info(f"  Checkpoint: {checkpoint_path}")
            logger.info(f"  Config: {config_path_str}")
            
            original_config_path = config_path_str
            # Use speaker 0 for clearest, most neutral English voice
            # Speaker 0 is typically the primary/best quality voice in multi-speaker models
            default_speaker_idx = 1  # Changed from 15 to 0 for better clarity
            num_speakers = 0
            
            if json is not None:
                try:
                    config_dict = json.loads(Path(config_path_str).read_text())
                    
                    if config_dict.get('model_args', {}).get('num_speakers', 0) > 1:
                        num_speakers = config_dict['model_args']['num_speakers']
                        default_speaker_idx = 1
                        logger.info(f"Multi-speaker model detected: {num_speakers} speakers available, using speaker_idx={default_speaker_idx}")
                    
                    if config_dict.get('phonemizer') == 'espeak':
                        logger.warning("Config uses espeak phonemizer - creating modified config for offline use")
                        
                        original_use_phonemes = config_dict.get('use_phonemes', True)
                        config_dict['use_phonemes'] = False
                        config_dict['phonemizer'] = None
                        if config_dict.get('text_cleaner') == 'phoneme_cleaners':
                            config_dict['text_cleaner'] = 'english_cleaners'
                        
                        if 'model_args' in config_dict and isinstance(config_dict['model_args'], dict):
                            if 'num_speakers' in config_dict['model_args'] and config_dict['model_args']['num_speakers'] > 1:
                                num_speakers_val = config_dict['model_args']['num_speakers']
                                config_dict['model_args']['use_speaker_embedding'] = True
                                config_dict['use_speaker_embedding'] = True
                                config_dict['num_speakers'] = num_speakers_val
                                if 'speakers_file' in config_dict['model_args']:
                                    config_dict['speakers_file'] = config_dict['model_args']['speakers_file']
                                if 'speaker_embedding_channels' in config_dict['model_args']:
                                    config_dict['speaker_embedding_channels'] = config_dict['model_args']['speaker_embedding_channels']
                                logger.info(f"Preserved speaker settings: {num_speakers_val} speakers, use_speaker_embedding=True")
                        
                        temp_config_path = TEMP_DIR / f"tts_config_{uuid.uuid4().hex}.json"
                        temp_config_path.parent.mkdir(parents=True, exist_ok=True)
                        temp_config_path.write_text(json.dumps(config_dict, indent=2))
                        config_path_str = str(temp_config_path)
                        logger.info(f"Created temporary config without espeak: {config_path_str}")
                except Exception as config_fix_error:
                    logger.warning(f"Could not modify config to remove espeak: {config_fix_error}")
            
            if Synthesizer is None:
                raise RuntimeError("Synthesizer not available. Cannot load TTS model.")
            
            logger.info("Loading TTS model using Synthesizer with modified config...")
            
            synthesizer_instance = Synthesizer(
                tts_checkpoint=checkpoint_path,
                tts_config_path=config_path_str,
                use_cuda=False
            )
            
            try:
                if hasattr(synthesizer_instance, 'tts_model') and hasattr(synthesizer_instance.tts_model, 'num_speakers'):
                    num_speakers_check = synthesizer_instance.tts_model.num_speakers
                    if num_speakers_check and num_speakers_check > 1:
                        num_speakers = num_speakers_check
                        default_speaker_idx = 1
                        logger.info(f"Multi-speaker model confirmed: {num_speakers} speakers, using speaker_idx={default_speaker_idx}")
                elif hasattr(synthesizer_instance, 'config'):
                    if hasattr(synthesizer_instance.config, 'model_args'):
                        config_num_speakers = getattr(synthesizer_instance.config.model_args, 'num_speakers', 0)
                        if config_num_speakers and config_num_speakers > 1:
                            num_speakers = config_num_speakers
                            default_speaker_idx = 1
                            logger.info(f"Multi-speaker model detected from config: {num_speakers} speakers, using speaker_idx={default_speaker_idx}")
            except Exception as e:
                logger.warning(f"Could not determine speaker count: {e}")
            
            class TTSModelWrapper:
                def __init__(self, synthesizer, speaker_idx=0, is_multi_speaker=False):
                    self.synthesizer = synthesizer
                    self.default_speaker_idx = speaker_idx
                    self.is_multi_speaker = is_multi_speaker
                    self.default_speaker_name = None
                    
                    if is_multi_speaker:
                        try:
                            if hasattr(synthesizer, 'tts_model') and hasattr(synthesizer.tts_model, 'speaker_manager'):
                                speaker_manager = synthesizer.tts_model.speaker_manager
                                if hasattr(speaker_manager, 'name_to_id') and speaker_manager.name_to_id:
                                    names = list(speaker_manager.name_to_id.keys())
                                    if names:
                                        if 0 <= speaker_idx < len(names):
                                            self.default_speaker_name = names[speaker_idx]
                                        else:
                                            self.default_speaker_name = names[0]
                                        logger.info(f"Default speaker_name set to '{self.default_speaker_name}' for speaker_idx={speaker_idx}")
                        except Exception as e:
                            logger.warning(f"Could not set default speaker_name: {e}")
                
                def _get_speaker_name(self, speaker_idx):
                    speaker_idx_int = int(speaker_idx)
                    try:
                        if hasattr(self.synthesizer, 'tts_model') and hasattr(self.synthesizer.tts_model, 'speaker_manager'):
                            speaker_manager = self.synthesizer.tts_model.speaker_manager
                            if hasattr(speaker_manager, 'name_to_id') and speaker_manager.name_to_id:
                                names = list(speaker_manager.name_to_id.keys())
                                if names:
                                    if 0 <= speaker_idx_int < len(names):
                                        return names[speaker_idx_int]
                                    else:
                                        logger.warning(f"speaker_idx={speaker_idx_int} out of range [0-{len(names)-1}], using first speaker")
                                        return names[0]
                    except Exception as e:
                        logger.debug(f"Error getting speaker name: {e}")
                    return self.default_speaker_name
                
                def _needs_speaker_idx(self):
                    try:
                        if hasattr(self.synthesizer, 'tts_model') and hasattr(self.synthesizer.tts_model, 'num_speakers'):
                            return self.synthesizer.tts_model.num_speakers > 1
                        if hasattr(self.synthesizer, 'config') and hasattr(self.synthesizer.config, 'model_args'):
                            num_speakers = getattr(self.synthesizer.config.model_args, 'num_speakers', 0)
                            return num_speakers > 1
                    except Exception:
                        pass
                    return self.is_multi_speaker
                
                def tts_to_file(self, text, file_path, **kwargs):
                    speaker_idx = kwargs.get('speaker_idx', self.default_speaker_idx)
                    
                    # QUALITY ENHANCEMENT: Slower speech for better clarity
                    # We'll use audio resampling for slower playback without pitch change
                    
                    if self.is_multi_speaker:
                        speaker_name = self._get_speaker_name(speaker_idx) or self.default_speaker_name
                        if not speaker_name:
                            raise RuntimeError(f"Could not determine speaker_name for speaker_idx={speaker_idx}. Cannot synthesize audio.")
                        
                        logger.info(f"Multi-speaker model: using speaker_name='{speaker_name}' (from speaker_idx={speaker_idx})")
                        wav = self.synthesizer.tts(text, speaker_name=speaker_name)
                    else:
                        wav = self.synthesizer.tts(text)
                    
                    # POST-PROCESSING: Slow down audio for MUCH better clarity
                    try:
                        import numpy as np
                        from scipy import signal
                        
                        # Ensure wav is numpy array
                        if not isinstance(wav, np.ndarray):
                            wav = np.array(wav, dtype=np.float32)
                        
                        # Get sample rate
                        sample_rate = 22050  # Default Coqui TTS
                        if hasattr(self.synthesizer, 'output_sample_rate'):
                            sample_rate = self.synthesizer.output_sample_rate
                        elif hasattr(self.synthesizer, 'config') and hasattr(self.synthesizer.config, 'audio'):
                            sample_rate = getattr(self.synthesizer.config.audio, 'sample_rate', 22050)
                        
                        # METHOD 1: Resample to slower rate (pitch remains same, duration increases)
                        # Slow by 40% = multiply duration by 1.67 (much slower, very clear)
                        slow_factor = 1.67  # 67% slower for MAXIMUM clarity
                        new_length = int(len(wav) * slow_factor)
                        
                        # High-quality resampling
                        wav_slowed = signal.resample(wav, new_length)
                        
                        # Normalize to prevent clipping
                        if np.max(np.abs(wav_slowed)) > 0:
                            wav_slowed = wav_slowed / np.max(np.abs(wav_slowed)) * 0.95
                        
                        # Save slowed audio
                        import soundfile as sf
                        sf.write(file_path, wav_slowed, sample_rate)
                        logger.info(f"✅ Audio slowed by 67% for MAXIMUM clarity (duration: {len(wav)/sample_rate:.1f}s → {len(wav_slowed)/sample_rate:.1f}s)")
                        
                    except ImportError as imp_err:
                        logger.warning(f"scipy or soundfile not available: {imp_err}, using original speed")
                        self.synthesizer.save_wav(wav, file_path)
                    except Exception as stretch_error:
                        # Fallback: save original if slowing fails
                        logger.warning(f"Audio slowing failed: {stretch_error}, using original speed")
                        self.synthesizer.save_wav(wav, file_path)
                
                def tts(self, text, **kwargs):
                    speaker_idx = kwargs.get('speaker_idx', self.default_speaker_idx)
                    
                    if self.is_multi_speaker:
                        speaker_name = self._get_speaker_name(speaker_idx) or self.default_speaker_name
                        if not speaker_name:
                            raise RuntimeError(f"Could not determine speaker_name for speaker_idx={speaker_idx}. Cannot synthesize audio.")
                        wav = self.synthesizer.tts(text, speaker_name=speaker_name)
                    else:
                        wav = self.synthesizer.tts(text)
                    
                    # Apply slower playback
                    try:
                        import numpy as np
                        from scipy import signal
                        
                        if not isinstance(wav, np.ndarray):
                            wav = np.array(wav, dtype=np.float32)
                        
                        # Slow down by 67% for clarity
                        slow_factor = 1.67
                        new_length = int(len(wav) * slow_factor)
                        wav_slowed = signal.resample(wav, new_length)
                        
                        # Normalize
                        if np.max(np.abs(wav_slowed)) > 0:
                            wav_slowed = wav_slowed / np.max(np.abs(wav_slowed)) * 0.95
                        
                        return wav_slowed
                    except Exception:
                        # Return original if slowing fails
                        return wav
            
            is_multi_speaker = num_speakers > 1
            if is_multi_speaker:
                logger.info(f"✅ Model is multi-speaker with {num_speakers} speakers - will always use speaker_idx={default_speaker_idx}")
            
            _tts_model = TTSModelWrapper(synthesizer_instance, default_speaker_idx, is_multi_speaker=is_multi_speaker)
            
            logger.info(f"✅ Local TTS model loaded successfully via Synthesizer (multi-speaker={is_multi_speaker}, speaker_idx={default_speaker_idx})")
            gc.collect()
            return _tts_model
                    
        except Exception as tts_error:
            error_msg = (
                f"Failed to load TTS model from {abs_model_path_str}\n"
                f"Config path: {config_path_abs}\n"
                f"Config exists: {config_path_abs.exists()}\n"
                f"Model files found: {len(model_files)}\n"
                f"Error: {str(tts_error)}\n"
                f"Error type: {type(tts_error).__name__}\n"
                f"\nTroubleshooting:\n"
                f"  1. Verify model files are complete and not corrupted\n"
                f"  2. Check TTS library version: pip show TTS\n"
                f"  3. Verify model format matches TTS library expectations\n"
                f"  4. Check if model_path has special characters or spaces\n"
                f"  5. Try loading model manually: python -c \"from TTS.api import TTS; TTS(model_path=r'{abs_model_path_str}')\""
            )
            logger.error(error_msg)
            import traceback
            logger.error(f"Full traceback:\n{traceback.format_exc()}")
            raise RuntimeError(error_msg) from tts_error
            
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        logger.error(f"TTS model loading failed: {e}")
        raise RuntimeError(
            f"Local TTS model is required but failed to load.\n"
            f"Online model download is disabled.\n"
            f"Error: {str(e)}\n"
            f"Please fix the local model setup and restart the server."
        ) from e
    except Exception as e:
        logger.error(f"Unexpected TTS model loading error: {e}", exc_info=True)
        raise RuntimeError(
            f"Unexpected error loading TTS model: {str(e)}\n"
            f"Please check server logs for details."
        ) from e


_tts_cache: Dict[str, str] = {}
_tts_cache_max_size = 50


def _detect_language_from_text(text: str) -> str:

    if not text or not text.strip():
        return "en"
    
    text_sample = text[:500]
    total_chars = len(text_sample)
    if total_chars == 0:
        return "en"
    
    urdu_char_count = 0
    hindi_char_count = 0
    english_char_count = 0
    
    urdu_unicode_ranges = [
        (0x0600, 0x06FF),
        (0x0750, 0x077F),
        (0x08A0, 0x08FF),
        (0xFB50, 0xFDFF),
        (0xFE70, 0xFEFF),
        (0x10E60, 0x10E7F),
    ]
    
    hindi_unicode_ranges = [
        (0x0900, 0x097F),
        (0x1CD0, 0x1CFF),
        (0xA8E0, 0xA8FF),
    ]
    
    urdu_specific_chars = [
        'ے', 'ی', 'ئ', 'ہ', 'ھ', 'ڑ', 'ڈ', 'ٹ', 'ں'
    ]
    
    hindi_specific_chars = [
        'ँ', 'ं', 'ः', 'ऋ', 'ॠ', 'ऌ', 'ॡ', 'ऍ', 'ऎ', 'ऐ', 'ऑ', 'ऒ', 'ओ', 'औ', 'ॉ'
    ]
    
    for char in text_sample:
        char_code = ord(char)
        
        for start, end in urdu_unicode_ranges:
            if start <= char_code <= end:
                urdu_char_count += 1
                break
        else:
            for start, end in hindi_unicode_ranges:
                if start <= char_code <= end:
                    hindi_char_count += 1
                    break
            else:
                if char in urdu_specific_chars:
                    urdu_char_count += 1
                elif char in hindi_specific_chars:
                    hindi_char_count += 1
                elif char.isalpha() and ord(char) < 128:
                    english_char_count += 1
    
    urdu_ratio = urdu_char_count / total_chars if total_chars > 0 else 0
    hindi_ratio = hindi_char_count / total_chars if total_chars > 0 else 0
    
    if urdu_char_count >= 3 or urdu_ratio >= 0.1:
        return "ur"
    
    if hindi_char_count >= 3 or hindi_ratio >= 0.1:
        return "hi"
    
    text_lower = text_sample.lower()
    
    urdu_common_words = [
        'ہے', 'ہیں', 'ہو', 'ہوا', 'ہوئی', 'ہوئے', 'کیا', 'کے', 'کو', 'سے', 'میں',
        'کا', 'کی', 'کے', 'اور', 'یا', 'لیکن', 'پر', 'تک', 'سے', 'تک', 'کے',
        'یہ', 'وہ', 'یہاں', 'وہاں', 'اب', 'تو', 'بھی', 'بہت', 'زیادہ', 'کم',
        'ہاں', 'نہیں', 'جی', 'نہ', 'ہوگا', 'ہوگی', 'ہوں', 'کیا', 'کیوں', 'کس',
        'کون', 'کب', 'کہاں', 'کیسے', 'تھا', 'تھی', 'تھے', 'ہوگا', 'ہوگی'
    ]
    
    hindi_common_words = [
        'है', 'हैं', 'हो', 'हुआ', 'हुई', 'हुए', 'क्या', 'के', 'को', 'से', 'में',
        'का', 'की', 'और', 'या', 'लेकिन', 'पर', 'तक', 'यह', 'वह', 'यहाँ', 'वहाँ',
        'अब', 'तो', 'भी', 'बहुत', 'ज्यादा', 'कम', 'हाँ', 'नहीं', 'जी', 'नहीं',
        'होगा', 'होगी', 'हूँ', 'क्या', 'क्यों', 'किस', 'कौन', 'कब', 'कहाँ', 'कैसे'
    ]
    
    urdu_word_matches = sum(1 for word in urdu_common_words if word in text_sample)
    hindi_word_matches = sum(1 for word in hindi_common_words if word in text_sample)
    
    roman_urdu_indicators = [
        'hai', 'hain', 'ho', 'hoga', 'hogi', 'tha', 'thi', 'the', 'kya', 'kia',
        'ky', 'ka', 'ki', 'ke', 'ko', 'se', 'mein', 'aur', 'ya', 'to', 'bhi',
        'bahut', 'zyada', 'kam', 'han', 'nahi', 'nahin', 'ji', 'yeh', 'woh',
        'yahan', 'wahan', 'ab', 'lekin', 'magar', 'par', 'tak', 'kya', 'kyun',
        'kis', 'kaun', 'kab', 'kahan', 'kaise', 'mera', 'meri', 'mere', 'ap',
        'tum', 'btao', 'btana', 'sahi', 'galat'
    ]
    
    roman_urdu_matches = sum(1 for word in roman_urdu_indicators if word in text_lower.split())
    
    roman_hindi_indicators = [
        'hai', 'hain', 'hoga', 'hogi', 'tha', 'thi', 'the', 'kya', 'ka', 'ki',
        'ke', 'ko', 'se', 'mein', 'aur', 'ya', 'to', 'bhi', 'bahut', 'jyada',
        'kam', 'han', 'nahi', 'nahin', 'ji', 'yeh', 'woh', 'yahan', 'wahan'
    ]
    
    roman_hindi_matches = sum(1 for word in roman_hindi_indicators if word in text_lower.split())
    
    if urdu_word_matches >= 2 or roman_urdu_matches >= 3:
        return "ur"
    
    if hindi_word_matches >= 2 or roman_hindi_matches >= 3:
        return "hi"
    
    return "en"


def _transliterate_urdu_hindi_to_english(text: str) -> str:
    """
    Convert Urdu/Hindi text to Roman English script for TTS.
    Enhanced with more comprehensive word mapping.
    """
    import re
    
    # Check if already mostly ASCII
    ascii_count = sum(1 for c in text if ord(c) < 128 and c.isalnum())
    if ascii_count / max(len(text), 1) > 0.7:
        return text
    
    # Comprehensive Urdu to Roman mapping
    urdu_to_roman = {
        # Common words
        'ہے': 'hai', 'ہیں': 'hain', 'ہو': 'ho', 'ہوا': 'hua', 'ہوئی': 'hui', 
        'ہوئے': 'hue', 'ہوں': 'hoon', 'ہوگا': 'hoga', 'ہوگی': 'hogi', 'ہوں': 'hun',
        'کیا': 'kya', 'کے': 'ke', 'کو': 'ko', 'سے': 'se', 'میں': 'mein',
        'کا': 'ka', 'کی': 'ki', 'اور': 'aur', 'یا': 'ya', 'لیکن': 'lekin',
        'یہ': 'yeh', 'وہ': 'woh', 'اب': 'ab', 'تو': 'to', 'بھی': 'bhi',
        'ہاں': 'han', 'نہیں': 'nahi', 'جی': 'ji', 'نہ': 'nah',
        # Pronouns & common
        'میرا': 'mera', 'میری': 'meri', 'میرے': 'mere', 'آپ': 'aap',
        'تم': 'tum', 'وہ': 'wo', 'ان': 'un', 'اس': 'is',
        # Verbs
        'تھا': 'tha', 'تھی': 'thi', 'تھے': 'the', 'گیا': 'gaya', 'گئی': 'gayi',
        'کیا': 'kiya', 'کرنا': 'karna', 'کرتا': 'karta', 'کرتی': 'karti',
        # Questions
        'کیوں': 'kyun', 'کیسے': 'kaise', 'کہاں': 'kahan', 'کب': 'kab',
        'کون': 'kaun', 'کس': 'kis', 'کیسا': 'kaisa',
        # Common phrases
        'بہت': 'bahut', 'زیادہ': 'zyada', 'کم': 'kam', 'سب': 'sab',
        'کچھ': 'kuch', 'بس': 'bas', 'ابھی': 'abhi', 'پھر': 'phir',
    }
    
    # Hindi to Roman mapping
    hindi_to_roman = {
        'है': 'hai', 'हैं': 'hain', 'हो': 'ho', 'हुआ': 'hua', 'हुई': 'hui',
        'हुए': 'hue', 'क्या': 'kya', 'के': 'ke', 'को': 'ko', 'से': 'se',
        'में': 'mein', 'का': 'ka', 'की': 'ki', 'और': 'aur', 'या': 'ya',
        'यह': 'yeh', 'वह': 'woh', 'अब': 'ab', 'تو': 'to', 'भी': 'bhi',
        'हाँ': 'han', 'नहीं': 'nahi', 'جی': 'ji', 'लेकिन': 'lekin',
    }
    
    result = text
    
    # Apply word-level transliteration
    for urdu, roman in urdu_to_roman.items():
        result = result.replace(urdu, f' {roman} ')
    for hindi, roman in hindi_to_roman.items():
        result = result.replace(hindi, f' {roman} ')
    
    # Remove remaining non-ASCII characters but keep spaces and punctuation
    result = re.sub(r'[^\x00-\x7F\s\.,!?;:\-]', '', result)
    
    # Clean up extra spaces
    result = re.sub(r'\s+', ' ', result).strip()
    
    # Safety check: if result is too short or empty, return original
    if len(result.strip()) < 3:
        logger.warning(f"Transliteration resulted in very short text: '{result}', keeping original")
        # Try to keep at least alphanumeric ASCII if any
        ascii_only = re.sub(r'[^\x00-\x7F]', ' ', text)
        ascii_only = re.sub(r'\s+', ' ', ascii_only).strip()
        if len(ascii_only) >= 3:
            return ascii_only
        # Last resort: describe the issue
        return "This text contains special characters that cannot be spoken."
    
    return result


def _clean_text_for_tts(text: str, language: str = "en") -> str:
    import re
    cleaned = text.strip()
    
    if language in ("ur", "hi"):
        cleaned = _transliterate_urdu_hindi_to_english(cleaned)
        logger.info(f"Transliterated {language} text to English for TTS")
    
    # Remove markdown formatting for clearer speech
    cleaned = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned)  # Bold
    cleaned = re.sub(r'\*([^*]+)\*', r'\1', cleaned)  # Italic
    cleaned = re.sub(r'^---+\s*$', '', cleaned, flags=re.MULTILINE)  # Horizontal lines
    cleaned = re.sub(r'^#{1,6}\s+', '', cleaned, flags=re.MULTILINE)  # Headers
    cleaned = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', cleaned)  # Links
    cleaned = re.sub(r'^\s*[-•*]\s+', '', cleaned, flags=re.MULTILINE)  # Bullets
    
    # Improve pronunciation clarity
    # Add pauses for better speech rhythm
    cleaned = re.sub(r'([.!?])([A-Z])', r'\1 \2', cleaned)  # Add space after sentence end
    cleaned = re.sub(r',', ', ', cleaned)  # Ensure space after commas
    cleaned = re.sub(r':', ': ', cleaned)  # Space after colons
    cleaned = re.sub(r';', '; ', cleaned)  # Space after semicolons
    
    # Normalize whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)
    cleaned = cleaned.strip()
    
    # Ensure minimum length for better synthesis
    if len(cleaned) < 3:
        return "."
    
    return cleaned if cleaned else "."


@router.get("/speakers")
async def get_available_speakers():
    """Get list of available speakers/voices for the TTS model"""
    try:
        tts = _get_tts_model()
        
        speakers = []
        if hasattr(tts, 'is_multi_speaker') and tts.is_multi_speaker:
            try:
                if hasattr(tts.synthesizer, 'tts_model') and hasattr(tts.synthesizer.tts_model, 'speaker_manager'):
                    speaker_manager = tts.synthesizer.tts_model.speaker_manager
                    if hasattr(speaker_manager, 'name_to_id') and speaker_manager.name_to_id:
                        names = list(speaker_manager.name_to_id.keys())
                        for idx, name in enumerate(names):
                            speakers.append({
                                "id": idx,
                                "name": name,
                                "speaker_idx": idx
                            })
                        logger.info(f"Found {len(speakers)} available speakers")
            except Exception as e:
                logger.warning(f"Could not get speaker list: {e}")
        
        return {
            "status": "success",
            "speakers": speakers,
            "count": len(speakers),
            "is_multi_speaker": getattr(tts, 'is_multi_speaker', False)
        }
    except Exception as e:
        logger.error(f"Failed to get speakers: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get speakers: {str(e)}") from e


@router.post("/synthesize")
async def synthesize_speech(payload: dict):
    try:
        text = (payload or {}).get("text", "").strip()
        language = (payload or {}).get("language", None)
        speaker_idx = (payload or {}).get("speaker_idx", None)
        
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        if not language or language == "en":
            detected_lang_from_text = _detect_language_from_text(text)
            if detected_lang_from_text != "en":
                language = detected_lang_from_text
                logger.info(f"Auto-detected language: {language} from text")
        else:
            detected_lang_from_text = _detect_language_from_text(text)
            if detected_lang_from_text in ("ur", "hi") and language not in ("ur", "urdu", "hi", "hindi"):
                language = detected_lang_from_text
                logger.info(f"Overriding provided language with detected: {language}")

        tts = _get_tts_model()
        
        if language in ("ur", "urdu"):
            normalized_lang = "ur"
        elif language in ("hi", "hindi"):
            normalized_lang = "hi"
        else:
            normalized_lang = "en"
        
        cleaned_text = _clean_text_for_tts(text, normalized_lang)
        
        if not cleaned_text or cleaned_text == ".":
            raise HTTPException(status_code=400, detail="Text is empty after cleaning")
        
        logger.debug(f"Text length: {len(text)}, Language: {normalized_lang}, Cleaned text length: {len(cleaned_text)}")

        cache_key = f"{text[:100]}_{normalized_lang}"
        if cache_key in _tts_cache:
            logger.info("Returning cached TTS audio")
            return {
                "status": "success",
                "audio": _tts_cache[cache_key],
                "audio_format": "wav",
                "cached": True
            }

        out_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
        
        try:
            kwargs = {}
            if speaker_idx is not None:
                kwargs['speaker_idx'] = int(speaker_idx)
                logger.info(f"Using speaker_idx={kwargs['speaker_idx']} for synthesis")
            
            tts.tts_to_file(
                text=cleaned_text,
                file_path=str(out_path),
                **kwargs
            )
        except RuntimeError as e:
            error_msg = str(e).lower()
            if "kernel size" in error_msg or "input size" in error_msg or "too short" in error_msg:
                logger.warning(f"Text too short after cleaning, adding padding: {error_msg}")
                padding = " This is additional text to meet minimum requirements. " * 3
                padded_text = cleaned_text + " " + padding
                try:
                    tts.tts_to_file(text=padded_text, file_path=str(out_path), **kwargs)
                except Exception as pad_error:
                    logger.error(f"TTS synthesis failed with padding: {pad_error}")
                    raise HTTPException(
                        status_code=400, 
                        detail=f"Text processing failed. Please try with longer text. Error: {str(pad_error)}"
                    ) from pad_error
            else:
                logger.error(f"TTS synthesis failed: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"TTS synthesis failed: {str(e)}"
                )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"TTS synthesis failed: {str(e)}"
            )

        audio_bytes = out_path.read_bytes()
        b64 = base64.b64encode(audio_bytes).decode("utf-8")
        data_url = f"data:audio/wav;base64,{b64}"

        if len(_tts_cache) >= _tts_cache_max_size:
            oldest_key = next(iter(_tts_cache))
            del _tts_cache[oldest_key]
        _tts_cache[cache_key] = data_url

        return {
            "status": "success",
            "audio": data_url,
            "audio_format": "wav",
            "cached": False
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("TTS synthesis failed")
        raise HTTPException(status_code=500, detail=str(e)) from e