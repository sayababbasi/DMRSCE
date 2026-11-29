import os
import torch
import re
import subprocess
from pathlib import Path

# Make melo import optional - fallback to gTTS if not available
try:
    # pyrefly: ignore [missing-import]
    from melo.api import TTS
    MELO_AVAILABLE = True
except ImportError:
    MELO_AVAILABLE = False
    TTS = None

from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)

if not MELO_AVAILABLE:
    logger.warning("MeloTTS not available - will use gTTS fallback for all TTS requests")

class MeloTTSWrapper:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MeloTTSWrapper, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.models = {}
        self._initialized = True
        logger.info(f"MeloTTS Wrapper initialized on device: {self.device}")

    def _get_model(self, language: str = 'EN'):
        """Lazy load model for specific language"""
        lang_code = language.upper()
        if lang_code not in self.models:
            logger.info(f"Loading MeloTTS model for language: {lang_code}")
            try:
                # MeloTTS automatically downloads models if not present
                self.models[lang_code] = TTS(language=lang_code, device=self.device)
                logger.info(f"Successfully loaded MeloTTS model for {lang_code}")
            except Exception as e:
                logger.error(f"Failed to load MeloTTS model for {lang_code}: {e}")
                raise RuntimeError(f"Could not load TTS model for language {lang_code}") from e
        
        return self.models[lang_code]

    def synthesize(self, text: str, output_path: str, speaker_id: int = None, speed: float = 1.0, language: str = 'EN'):
        """
        Synthesize text to speech
        
        Args:
            text: Text to synthesize
            output_path: Path to save the audio file
            speaker_id: Speaker ID (for English: 0=US, 1=BR, 2=IN, 3=AU, 4=Default)
            speed: Speech speed (1.0 is normal)
            language: Language code (EN, ES, FR, ZH, JP, KR)
        """
        # Filter out special characters but keep text, numbers, %, $, -, +, ., ,, ?, '
        text = re.sub(r'[^a-zA-Z0-9\s\%\$\-\+\.\,\?\']', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()

        try:
            # If Melo is not available, use gTTS fallback immediately
            if not MELO_AVAILABLE:
                logger.info("Using gTTS fallback (Melo not available)")
                return synthesize_fallback_gtts(text, output_path, language)
            
            try:
                model = self._get_model(language)
                
                # Default to EN speaker mapping if not provided
                # English accents: EN-US, EN-BR, EN-IN, EN-AU, EN-Default
                if language.upper() == 'EN' and speaker_id is None:
                    speaker_id = 4 # Default accent
                    
                # model.hps.data.spk2id # Access check
                
                model.tts_to_file(text, speaker_id, output_path, speed=speed)
                return True
            except Exception as e:
                logger.warning(f"MeloTTS synthesis failed, attempting fallback: {e}")
                return synthesize_fallback_gtts(text, output_path, language)
                
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            raise
            
    def get_speakers(self, language: str = 'EN'):
        """Return available speakers/accents for the language"""
        if language.upper() == 'EN':
            return [
                {"id": 0, "name": "American (US)"},
                {"id": 1, "name": "British (BR)"},
                {"id": 2, "name": "Indian (IN)"},
                {"id": 3, "name": "Australian (AU)"},
                {"id": 4, "name": "Default (EN)"}
            ]
        return [{"id": 0, "name": "Default"}]

# Global instance
_melo_tts = None

def get_melo_tts():
    global _melo_tts
    if _melo_tts is None:
        _melo_tts = MeloTTSWrapper()
    return _melo_tts


# Fallback implementation
def synthesize_fallback_gtts(text: str, output_path: str, language: str = 'EN'):
    """Fallback TTS using edge-tts (Super natural human voice)"""
    try:
        lang_code = language.upper()
        voice = 'en-US-JennyNeural' # Default high-quality female voice
        
        if lang_code == 'EN':
            voice = 'en-US-JennyNeural'
        elif lang_code == 'ES':
            voice = 'es-ES-ElviraNeural'
        elif lang_code == 'FR':
            voice = 'fr-FR-DeniseNeural'
        elif lang_code == 'ZH':
            voice = 'zh-CN-XiaoxiaoNeural'
        elif lang_code == 'JP':
            voice = 'ja-JP-NanamiNeural'
        elif lang_code == 'KR':
            voice = 'ko-KR-SunHiNeural'
            
        # Use subprocess to run edge-tts CLI synchronously
        cmd = ["edge-tts", "--text", text, "--voice", voice, "--write-media", output_path]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True
    except Exception as e:
        logger.error(f"edge-tts Fallback failed: {e}")
        # Last resort: gTTS
        try:
            from gtts import gTTS
            lang_c = language.lower()
            if lang_c == 'zh': lang_c = 'zh-cn'
            tts = gTTS(text=text, lang=lang_c, slow=False)
            tts.save(output_path)
            return True
        except Exception as e2:
            raise RuntimeError(f"All TTS methods failed. Fallback error: {e2}")
