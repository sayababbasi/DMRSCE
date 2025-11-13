"""
Day 2: YouTube Downloader & Audio Extraction Test Script

This script tests:
1. YouTube audio download functionality
2. Audio extraction to WAV format
3. Error handling for invalid URLs
4. Logging functionality
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.youtube.yt_downloader import download_audio, _validate_youtube_url
from app.ml.youtube.audio_extractor import extract_wav
from app.core.utils import get_logger

logger = get_logger()

def test_url_validation():
    """Test YouTube URL validation."""
    print("=" * 60)
    print("Day 2 Test: URL Validation")
    print("=" * 60)
    
    valid_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "http://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "www.youtube.com/watch?v=dQw4w9WgXcQ"
    ]
    
    invalid_urls = [
        "https://www.google.com",
        "not-a-url",
        "https://www.youtube.com",
        ""
    ]
    
    print("\nTesting valid URLs:")
    all_valid_passed = True
    for url in valid_urls:
        is_valid = _validate_youtube_url(url)
        status = "[OK]" if is_valid else "[FAIL]"
        print(f"  {status} {url}")
        if not is_valid:
            all_valid_passed = False
    
    print("\nTesting invalid URLs:")
    all_invalid_passed = True
    for url in invalid_urls:
        is_valid = _validate_youtube_url(url)
        status = "[OK]" if not is_valid else "[FAIL]"  # Should be invalid
        print(f"  {status} {url} (should be invalid)")
        if is_valid:
            all_invalid_passed = False
    
    return all_valid_passed and all_invalid_passed

def test_youtube_download():
    """Test YouTube audio download."""
    print("\n" + "=" * 60)
    print("Day 2 Test: YouTube Audio Download")
    print("=" * 60)
    
    # Use a short test video (Rick Astley - Never Gonna Give You Up)
    # This is a well-known short video that's always available
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test"
    
    print(f"\nTest URL: {test_url}")
    print(f"Output directory: {output_dir}")
    
    try:
        print("\nStep 1: Downloading audio...")
        audio_file = download_audio(test_url, output_dir / "raw")
        
        if audio_file.exists():
            file_size_mb = audio_file.stat().st_size / (1024 * 1024)
            print(f"[OK] Download successful!")
            print(f"  File: {audio_file.name}")
            print(f"  Size: {file_size_mb:.2f} MB")
            print(f"  Path: {audio_file}")
            return audio_file
        else:
            print(f"[FAIL] Download failed: File not found")
            return None
            
    except ValueError as e:
        print(f"[FAIL] URL validation error: {e}")
        return None
    except Exception as e:
        print(f"[FAIL] Download failed: {e}")
        logger.exception("Download error details:")
        return None

def test_audio_extraction(audio_file: Path):
    """Test audio extraction to WAV format."""
    print("\n" + "=" * 60)
    print("Day 2 Test: Audio Extraction to WAV")
    print("=" * 60)
    
    if audio_file is None or not audio_file.exists():
        print("[FAIL] Cannot test extraction: Audio file not available")
        return None
    
    output_dir = audio_file.parent.parent / "processed"
    wav_file = output_dir / (audio_file.stem + ".wav")
    
    print(f"\nInput file: {audio_file.name}")
    print(f"Output file: {wav_file.name}")
    print(f"Output directory: {output_dir}")
    
    try:
        print("\nStep 2: Extracting WAV audio...")
        extracted_file = extract_wav(audio_file, wav_file)
        
        if extracted_file.exists():
            file_size_mb = extracted_file.stat().st_size / (1024 * 1024)
            print(f"[OK] Extraction successful!")
            print(f"  File: {extracted_file.name}")
            print(f"  Size: {file_size_mb:.2f} MB")
            print(f"  Path: {extracted_file}")
            return extracted_file
        else:
            print(f"[FAIL] Extraction failed: File not found")
            return None
            
    except FileNotFoundError as e:
        print(f"[FAIL] Input file error: {e}")
        return None
    except RuntimeError as e:
        print(f"[FAIL] FFmpeg error: {e}")
        print("  Please check FFmpeg installation")
        return None
    except Exception as e:
        print(f"[FAIL] Extraction failed: {e}")
        logger.exception("Extraction error details:")
        return None

def test_error_handling():
    """Test error handling for edge cases."""
    print("\n" + "=" * 60)
    print("Day 2 Test: Error Handling")
    print("=" * 60)
    
    test_cases = [
        {
            "name": "Invalid URL",
            "url": "https://www.google.com",
            "should_fail": True
        },
        {
            "name": "Empty URL",
            "url": "",
            "should_fail": True
        },
        {
            "name": "Non-existent video (fake ID)",
            "url": "https://www.youtube.com/watch?v=xxxxxxxxxxx",
            "should_fail": True
        }
    ]
    
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test_errors"
    
    for test_case in test_cases:
        print(f"\nTesting: {test_case['name']}")
        try:
            download_audio(test_case["url"], output_dir)
            if test_case["should_fail"]:
                print(f"  [FAIL] Expected failure but succeeded")
            else:
                print(f"  [OK] Success as expected")
        except (ValueError, RuntimeError) as e:
            if test_case["should_fail"]:
                print(f"  [OK] Failed as expected: {type(e).__name__}")
            else:
                print(f"  [FAIL] Unexpected failure: {e}")
        except Exception as e:
            print(f"  [WARN] Unexpected error type: {type(e).__name__}: {e}")

def test_complete_pipeline():
    """Test complete pipeline (download + extract)."""
    print("\n" + "=" * 60)
    print("Day 2 Test: Complete Pipeline")
    print("=" * 60)
    
    from app.ml.youtube.yt_pipeline import process_video
    
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test_pipeline"
    
    print(f"\nTest URL: {test_url}")
    print(f"Output directory: {output_dir}")
    
    try:
        print("\nRunning complete pipeline...")
        result = process_video(test_url, output_dir)
        
        if result.get("status") == "success":
            print("[OK] Pipeline completed successfully!")
            print(f"  Raw audio: {result.get('raw_audio')}")
            print(f"  WAV audio: {result.get('wav_audio')}")
            print(f"  Message: {result.get('message')}")
            return True
        else:
            print(f"[FAIL] Pipeline failed: {result}")
            return False
            
    except Exception as e:
        print(f"[FAIL] Pipeline failed: {e}")
        logger.exception("Pipeline error details:")
        return False

def main():
    """Run all Day 2 tests."""
    print("\n" + "=" * 60)
    print("D-MRSCE Day 2: YouTube Downloader & Audio Extraction")
    print("Developer 2: YouTube + Speech Pipeline")
    print("=" * 60 + "\n")
    
    results = {
        "URL Validation": test_url_validation(),
        "YouTube Download": False,
        "Audio Extraction": False,
        "Error Handling": True,  # Always pass (informational)
        "Complete Pipeline": False
    }
    
    # Test download
    audio_file = test_youtube_download()
    results["YouTube Download"] = audio_file is not None
    
    # Test extraction
    if audio_file:
        wav_file = test_audio_extraction(audio_file)
        results["Audio Extraction"] = wav_file is not None
    
    # Test error handling (informational)
    test_error_handling()
    
    # Test complete pipeline
    results["Complete Pipeline"] = test_complete_pipeline()
    
    print("\n" + "=" * 60)
    print("Day 2 Test Results Summary")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
    
    print("=" * 60)
    
    all_passed = all(results.values())
    if all_passed:
        print("\n[SUCCESS] All Day 2 tests PASSED!")
        print("  Ready to proceed to Day 3 tasks.")
    else:
        print("\n[ERROR] Some Day 2 tests FAILED!")
        print("  Please fix the issues above before proceeding.")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())

