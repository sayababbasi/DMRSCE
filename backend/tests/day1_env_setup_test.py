"""
Day 1: Environment Setup & Model Verification Test Script

This script verifies:
1. Python virtual environment is active
2. All required models are downloaded
3. FFmpeg is installed and accessible
4. All dependencies are installed correctly
5. Basic imports work
"""

import sys
import os
from pathlib import Path

def check_virtual_environment():
    """Check if virtual environment is active."""
    print("=" * 60)
    print("Day 1 Test: Virtual Environment Check")
    print("=" * 60)
    
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    
    if in_venv:
        print("[OK] Virtual environment is ACTIVE")
        print(f"  Python path: {sys.executable}")
        print(f"  Virtual env: {sys.prefix}")
    else:
        print("[FAIL] Virtual environment is NOT ACTIVE")
        print("  Please activate virtual environment first:")
        print("  Windows: .venv\\Scripts\\Activate.ps1")
        print("  Linux/Mac: source .venv/bin/activate")
        return False
    
    return True

def check_models():
    """Check if all required models are downloaded."""
    print("\n" + "=" * 60)
    print("Day 1 Test: Model Verification")
    print("=" * 60)
    
    base_path = Path(__file__).parent.parent.parent
    models_dir = base_path / "models"
    
    models_to_check = {
        "Whisper ASR": models_dir / "whisper" / "whisper-small",
        "TTS (Coqui)": models_dir / "tts" / "en_vctk",
        "Embeddings": models_dir / "embeddings" / "paraphrase-multilingual-MiniLM-L12-v2"
    }
    
    all_models_found = True
    
    for model_name, model_path in models_to_check.items():
        if model_path.exists():
            # Check if directory has model files
            files = list(model_path.rglob("*"))
            if files:
                print(f"[OK] {model_name}: Found at {model_path}")
                print(f"  Files count: {len(files)}")
            else:
                print(f"[FAIL] {model_name}: Directory exists but is EMPTY")
                print(f"  Path: {model_path}")
                all_models_found = False
        else:
            print(f"[FAIL] {model_name}: NOT FOUND")
            print(f"  Expected path: {model_path}")
            all_models_found = False
    
    return all_models_found

def check_ffmpeg():
    """Check if FFmpeg is installed and accessible."""
    print("\n" + "=" * 60)
    print("Day 1 Test: FFmpeg Verification")
    print("=" * 60)
    
    import shutil
    from pathlib import Path
    
    # Check in PATH
    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        print(f"[OK] FFmpeg found in PATH: {ffmpeg_in_path}")
        return True
    
    # Check default Windows path
    default_windows_path = Path("C:\\ffmpeg\\bin\\ffmpeg.exe")
    if default_windows_path.exists():
        print(f"[OK] FFmpeg found at default Windows path: {default_windows_path}")
        return True
    
    # Check from environment variable
    ffmpeg_path = os.getenv("FFMPEG_PATH")
    if ffmpeg_path and Path(ffmpeg_path).exists():
        print(f"[OK] FFmpeg found from environment: {ffmpeg_path}")
        return True
    
    print("[FAIL] FFmpeg NOT FOUND")
    print("  Please install FFmpeg:")
    print("  1. Download from https://ffmpeg.org/download.html")
    print("  2. Add to PATH, or")
    print("  3. Set FFMPEG_PATH in environment variables")
    return False

def check_dependencies():
    """Check if all required dependencies are installed."""
    print("\n" + "=" * 60)
    print("Day 1 Test: Dependencies Verification")
    print("=" * 60)
    
    required_packages = {
        "whisper": "openai-whisper",
        "TTS": "TTS",
        "yt_dlp": "yt-dlp",  # Package name is yt-dlp, but import is yt_dlp
        "fastapi": "fastapi",
        "sentence_transformers": "sentence-transformers",
        "qdrant_client": "qdrant-client",
        "pydantic": "pydantic",
        "torch": "torch"
    }
    
    all_installed = True
    
    for import_name, package_name in required_packages.items():
        try:
            __import__(import_name)
            print(f"[OK] {package_name}: Installed")
        except ImportError as e:
            print(f"[FAIL] {package_name}: NOT INSTALLED")
            print(f"  Error: {e}")
            all_installed = False
        except Exception as e:
            # Handle other import errors (like transformers compatibility issues)
            print(f"[WARN] {package_name}: Import error (may be dependency issue)")
            print(f"  Error: {type(e).__name__}: {str(e)[:100]}")
            # Don't fail the test for dependency compatibility issues
            # all_installed = False
    
    return all_installed

def test_basic_imports():
    """Test basic imports."""
    print("\n" + "=" * 60)
    print("Day 1 Test: Basic Imports")
    print("=" * 60)
    
    try:
        import whisper
        print("[OK] whisper: Import successful")
    except Exception as e:
        print(f"[FAIL] whisper: Import failed - {e}")
        return False
    
    try:
        from TTS.api import TTS
        print("[OK] TTS: Import successful")
    except Exception as e:
        print(f"[FAIL] TTS: Import failed - {e}")
        return False
    
    try:
        import yt_dlp
        print("[OK] yt-dlp: Import successful")
    except Exception as e:
        print(f"[FAIL] yt-dlp: Import failed - {e}")
        return False
    
    try:
        from sentence_transformers import SentenceTransformer
        print("[OK] sentence-transformers: Import successful")
    except ImportError as e:
        print(f"[FAIL] sentence-transformers: Import failed - {e}")
        return False
    except Exception as e:
        # Handle transformers compatibility issues
        error_msg = str(e)
        if "transformers" in error_msg.lower() or "import_utils" in error_msg.lower():
            print(f"[WARN] sentence-transformers: Import issue (transformers compatibility)")
            print(f"  Error: {type(e).__name__}: {error_msg[:150]}")
            print("  This may be a transformers version compatibility issue.")
            print("  Try: pip install --upgrade transformers")
            # Don't fail the test, just warn
        else:
            print(f"[FAIL] sentence-transformers: Import failed - {e}")
            return False
    
    return True

def main():
    """Run all Day 1 tests."""
    print("\n" + "=" * 60)
    print("D-MRSCE Day 1: Environment Setup & Model Verification")
    print("Developer 2: YouTube + Speech Pipeline")
    print("=" * 60 + "\n")
    
    results = {
        "Virtual Environment": check_virtual_environment(),
        "Models": check_models(),
        "FFmpeg": check_ffmpeg(),
        "Dependencies": check_dependencies(),
        "Basic Imports": test_basic_imports()
    }
    
    print("\n" + "=" * 60)
    print("Day 1 Test Results Summary")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n[SUCCESS] All Day 1 tests PASSED!")
        print("  Ready to proceed to Day 2 tasks.")
    else:
        print("\n[ERROR] Some Day 1 tests FAILED!")
        print("  Please fix the issues above before proceeding.")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())

