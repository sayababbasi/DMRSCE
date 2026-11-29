from pathlib import Path
from typing import Optional

# pyrefly: ignore [missing-import]
from TTS.api import TTS

from app.core.config import get_settings
from app.core.utils import get_logger

logger = get_logger()
settings = get_settings()

_tts_instance: Optional[TTS] = None


def _load_tts() -> TTS:
    global _tts_instance
    if _tts_instance is not None:
        return _tts_instance

    model_path = Path(settings.tts_model_path)
    if not model_path.exists():
        raise FileNotFoundError(
            f"TTS model not found at {model_path}. "
            "Follow docs/asr-tts-pipeline.md to download weights."
        )

    logger.info("Loading Coqui TTS model from %s", model_path)
    _tts_instance = TTS(model_path=str(model_path))
    return _tts_instance


def synthesize_to_file(text: str, output_path: Path) -> Path:
    tts = _load_tts()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tts.tts_to_file(text=text, file_path=str(output_path))
    return output_path

