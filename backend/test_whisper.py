
import os
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent
sys.path.append(str(backend_dir))

from app.ml.speech.whisper_infer import transcribe
from app.core.config import get_settings

def test_whisper():
    print("Testing Whisper Transcription...")
    
    # helper to print settings
    settings = get_settings()
    print(f"Model Path: {settings.whisper_model_path}")
    print(f"Model Size: {settings.WHISPER_MODEL_SIZE}")
    print(f"Device: {settings.WHISPER_DEVICE}")

    audio_file = backend_dir / "hello_small.wav"
    if not audio_file.exists():
        print(f"Error: {audio_file} not found.")
        return

    try:
        result = transcribe(audio_path=audio_file)
        print("\nTranscription Result:")
        print(result["full_text"])
        print("\nSuccess!")
    except Exception as e:
        print(f"\nError during transcription: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_whisper()
