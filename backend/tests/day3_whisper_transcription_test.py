import sys
import json
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.speech.whisper_infer import (
    transcribe,
    get_model_info,
    clear_model_cache,
    _load_whisper_model
)
from app.ml.youtube.yt_pipeline import process_video
from app.core.utils import get_logger
from app.core.config import get_settings

logger = get_logger()
settings = get_settings()


def test_model_loading():
    """Test Whisper model loading and caching."""
    print("\n" + "=" * 60)
    print("Day 3 Test: Model Loading & Caching")
    print("=" * 60)
    
    try:
        # Check model file location first
        from app.core.config import get_settings
        settings = get_settings()
        model_path = settings.whisper_model_path
        model_size = settings.WHISPER_MODEL_SIZE
        
        print(f"\nModel Configuration:")
        print(f"  Model Size: {model_size}")
        print(f"  Expected Path: {model_path}")
        
        # Check for model file
        possible_locations = [
            model_path.parent / f"{model_size}.pt",
            model_path / f"{model_size}.pt",
        ]
        
        print(f"\nChecking for model file:")
        model_found = False
        for loc in possible_locations:
            exists = loc.exists()
            status = "[FOUND]" if exists else "[NOT FOUND]"
            print(f"  {status} {loc}")
            if exists:
                model_found = True
                file_size_mb = loc.stat().st_size / (1024 * 1024)
                print(f"    Size: {file_size_mb:.2f} MB")
        
        if not model_found:
            print("\n[WARN] Model file not found in expected locations.")
            print("  Model will be downloaded on first use.")
        
        print("\nStep 1: Loading model (first time)...")
        print("  (Check logs above to see if model is downloaded or loaded from file)")
        model1 = _load_whisper_model()
        
        if model1 is None:
            print("[FAIL] Model is None")
            return False
        
        print("[OK] Model loaded successfully")
        
        print("\nStep 2: Loading model again (should use cache)...")
        model2 = _load_whisper_model()
        
        if model1 is not model2:
            print("[WARN] Model instances are different (may be expected)")
        else:
            print("[OK] Model caching working (same instance returned)")
        
        print("\nStep 3: Getting model info...")
        info = get_model_info()
        print(f"[OK] Model Info:")
        print(f"  Loaded: {info['loaded']}")
        print(f"  Model Size: {info['model_size']}")
        print(f"  Device: {info['device']}")
        print(f"  Model Path: {info['model_path']}")
        if info.get('cuda_available'):
            print(f"  GPU Memory: {info.get('gpu_memory_mb', 'N/A')} MB")
        
        return True
        
    except Exception as e:
        print(f"[FAIL] Model loading failed: {e}")
        logger.exception("Model loading error details:")
        return False


def validate_timestamps(result: Dict[str, Any], audio_file: Path) -> bool:
    """
    Validate timestamp correctness in transcription results.
    
    Args:
        result: Transcription result dictionary
        audio_file: Path to audio file for duration validation
        
    Returns:
        True if all timestamp validations pass, False otherwise
    """
    print("\nStep 4: Validating Timestamps...")
    
    all_valid = True
    
    # Get actual audio duration
    try:
        from app.ml.youtube.audio_extractor import get_audio_info
        audio_info = get_audio_info(audio_file)
        actual_duration = audio_info.duration
    except Exception:
        actual_duration = None
        print("  [WARN] Could not get actual audio duration for validation")
    
    total_duration = result.get('total_duration', 0.0)
    segments = result.get('segments', [])
    
    # Validate total_duration
    if total_duration <= 0:
        print(f"  [FAIL] Invalid total_duration: {total_duration:.2f}s (must be > 0)")
        all_valid = False
    else:
        print(f"  [OK] Total duration: {total_duration:.2f}s")
        
        # Compare with actual audio duration if available
        if actual_duration is not None:
            duration_diff = abs(total_duration - actual_duration)
            tolerance = 2.0  # Allow 2 seconds difference (Whisper may round)
            if duration_diff > tolerance:
                print(f"  [WARN] Duration mismatch: reported {total_duration:.2f}s, actual {actual_duration:.2f}s (diff: {duration_diff:.2f}s)")
            else:
                print(f"  [OK] Duration matches audio file: {actual_duration:.2f}s")
    
    # Validate segments
    if not segments:
        print("  [WARN] No segments found in transcription")
        return all_valid
    
    print(f"  Validating {len(segments)} segments...")
    
    prev_end = -1.0
    segment_issues = []
    
    for i, seg in enumerate(segments):
        seg_id = seg.get('id', i)
        start = seg.get('start', -1.0)
        end = seg.get('end', -1.0)
        
        # Check if timestamps are present
        if start < 0 or end < 0:
            segment_issues.append(f"Segment {seg_id}: Missing or invalid timestamps (start={start}, end={end})")
            all_valid = False
            continue
        
        # Check end > start
        if end <= start:
            segment_issues.append(f"Segment {seg_id}: end ({end:.2f}s) <= start ({start:.2f}s)")
            all_valid = False
        
        # Check timestamps are within bounds
        if start < 0:
            segment_issues.append(f"Segment {seg_id}: start ({start:.2f}s) < 0")
            all_valid = False
        
        if end > total_duration + 1.0:  # Allow 1s tolerance for rounding
            segment_issues.append(f"Segment {seg_id}: end ({end:.2f}s) > total_duration ({total_duration:.2f}s)")
            all_valid = False
        
        # Check sequential ordering (allow small overlap for chunking, but warn if too large)
        if prev_end >= 0:
            gap = start - prev_end
            if gap < -5.0:  # More than 5s overlap is suspicious
                segment_issues.append(f"Segment {seg_id}: Large overlap with previous ({gap:.2f}s)")
            elif gap > 10.0:  # More than 10s gap is suspicious
                segment_issues.append(f"Segment {seg_id}: Large gap from previous ({gap:.2f}s)")
        
        prev_end = end
    
    # Report issues
    if segment_issues:
        print(f"  [FAIL] Found {len(segment_issues)} timestamp issues:")
        for issue in segment_issues[:10]:  # Show first 10 issues
            print(f"    - {issue}")
        if len(segment_issues) > 10:
            print(f"    ... and {len(segment_issues) - 10} more issues")
        all_valid = False
    else:
        print("  [OK] All segment timestamps are valid")
        print(f"  [OK] Segments are sequential (last segment ends at {prev_end:.2f}s)")
    
    # Validate segment count matches
    num_segments = result.get('num_segments', 0)
    if num_segments != len(segments):
        print(f"  [FAIL] Segment count mismatch: num_segments={num_segments}, actual segments={len(segments)}")
        all_valid = False
    else:
        print(f"  [OK] Segment count matches: {num_segments}")
    
    return all_valid


def test_basic_transcription(audio_file: Path):
    """Test basic transcription functionality."""
    print("\n" + "=" * 60)
    print("Day 3 Test: Basic Transcription")
    print("=" * 60)
    
    if not audio_file or not audio_file.exists():
        print("[SKIP] No audio file available for testing")
        return False
    
    try:
        print(f"\nAudio file: {audio_file.name}")
        print(f"File size: {audio_file.stat().st_size / (1024 * 1024):.2f} MB")
        
        print("\nStep 1: Running transcription...")
        result = transcribe(audio_file, enable_chunking=False)
        
        # Check output structure
        required_fields = [
            "audio_file", "language", "full_text", 
            "segments", "total_duration", "num_segments", "metadata"
        ]
        
        print("\nStep 2: Validating output structure...")
        all_fields_present = True
        for field in required_fields:
            if field not in result:
                print(f"[FAIL] Missing field: {field}")
                all_fields_present = False
            else:
                print(f"[OK] Field present: {field}")
        
        if not all_fields_present:
            return False
        
        # Display results
        print("\nStep 3: Transcription Results:")
        print(f"  Language: {result['language']}")
        print(f"  Language Probability: {result.get('language_probability', 'N/A')}")
        print(f"  Total Duration: {result['total_duration']:.2f} seconds")
        print(f"  Number of Segments: {result['num_segments']}")
        print(f"  Full Text Length: {len(result['full_text'])} characters")
        
        # Show first few segments
        if result['segments']:
            print("\n  First 3 Segments:")
            for i, seg in enumerate(result['segments'][:3]):
                print(f"    Segment {i+1}:")
                print(f"      Time: {seg['start']:.2f}s - {seg['end']:.2f}s")
                print(f"      Duration: {seg['end'] - seg['start']:.2f}s")
                print(f"      Text: {seg['text'][:80]}...")
                print(f"      Confidence: {seg['confidence']:.4f}")
        
        # Validate timestamps
        timestamp_valid = validate_timestamps(result, audio_file)
        
        # Check if text is not empty
        if not result['full_text'].strip():
            print("\n[WARN] Transcription text is empty")
        else:
            print(f"\n[OK] Transcription successful!")
            print(f"  Sample text: {result['full_text'][:100]}...")
        
        return timestamp_valid
        
    except Exception as e:
        print(f"[FAIL] Transcription failed: {e}")
        logger.exception("Transcription error details:")
        return False


def test_structured_output(audio_file: Path):
    """Test structured output format."""
    print("\n" + "=" * 60)
    print("Day 3 Test: Structured Output Format")
    print("=" * 60)
    
    if not audio_file or not audio_file.exists():
        print("[SKIP] No audio file available for testing")
        return False
    
    try:
        print("\nStep 1: Getting transcription with structured output...")
        result = transcribe(audio_file, enable_chunking=False)
        
        print("\nStep 2: Validating JSON structure...")
        # Try to serialize to JSON to ensure it's valid
        try:
            json_str = json.dumps(result, indent=2)
            print("[OK] Output is valid JSON")
        except Exception as e:
            print(f"[FAIL] Output is not valid JSON: {e}")
            return False
        
        print("\nStep 3: Checking segment structure...")
        if result['segments']:
            first_seg = result['segments'][0]
            seg_fields = ["id", "start", "end", "text", "confidence"]
            
            all_seg_fields = True
            for field in seg_fields:
                if field not in first_seg:
                    print(f"[FAIL] Segment missing field: {field}")
                    all_seg_fields = False
                else:
                    print(f"[OK] Segment has field: {field}")
            
            if not all_seg_fields:
                return False
        
        print("\nStep 4: Checking metadata...")
        if "metadata" in result:
            print("[OK] Metadata present")
            print(f"  Model Size: {result['metadata'].get('model_size', 'N/A')}")
            print(f"  Device: {result['metadata'].get('device', 'N/A')}")
        else:
            print("[WARN] Metadata not present")
        
        # Validate timestamps
        print("\nStep 5: Validating timestamps...")
        timestamp_valid = validate_timestamps(result, audio_file)
        
        # Save sample output to file
        output_file = Path(__file__).parent.parent.parent / "data" / "youtube" / "test" / "transcription_sample.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"\n[OK] Sample output saved to: {output_file}")
        
        return timestamp_valid
        
    except Exception as e:
        print(f"[FAIL] Structured output test failed: {e}")
        logger.exception("Error details:")
        return False


def test_chunking_strategy(audio_file: Path):
    """Test chunking strategy for long audio files."""
    print("\n" + "=" * 60)
    print("Day 3 Test: Chunking Strategy")
    print("=" * 60)
    
    if not audio_file or not audio_file.exists():
        print("[SKIP] No audio file available for testing")
        return False
    
    try:
        # Get audio duration
        from app.ml.youtube.audio_extractor import get_audio_info
        audio_info = get_audio_info(audio_file)
        duration = audio_info.duration
        
        if duration is None:
            print("[SKIP] Could not determine audio duration")
            return False
        
        print(f"\nAudio duration: {duration:.2f} seconds")
        print(f"Chunking threshold: {settings.WHISPER_LONG_FILE_THRESHOLD_SECONDS} seconds")
        print(f"Chunk length: {settings.WHISPER_CHUNK_LENGTH_SECONDS} seconds")
        
        # Test with chunking enabled
        if duration > settings.WHISPER_LONG_FILE_THRESHOLD_SECONDS:
            print("\nStep 1: Testing with chunking (long file)...")
            
            chunk_count = [0]
            def progress_callback(current, total):
                chunk_count[0] = current + 1
                print(f"  Progress: Chunk {chunk_count[0]}/{total}")
            
            result = transcribe(
                audio_file,
                enable_chunking=True,
                progress_callback=progress_callback
            )
            
            if "chunking" in result:
                chunk_info = result["chunking"]
                print(f"\n[OK] Chunking was used:")
                print(f"  Number of chunks: {chunk_info.get('num_chunks', 'N/A')}")
                print(f"  Chunk length: {chunk_info.get('chunk_length_seconds', 'N/A')}s")
                print(f"  Total duration: {chunk_info.get('total_duration', 'N/A')}s")
                
                # Validate timestamps with chunking
                print("\nStep 2: Validating timestamps with chunking...")
                timestamp_valid = validate_timestamps(result, audio_file)
                
                # Additional chunking-specific validation
                print("\nStep 3: Validating chunking timestamps...")
                if result.get('segments'):
                    # Check that timestamps span the full duration
                    first_seg = result['segments'][0]
                    last_seg = result['segments'][-1]
                    print(f"  First segment starts at: {first_seg['start']:.2f}s")
                    print(f"  Last segment ends at: {last_seg['end']:.2f}s")
                    print(f"  Total duration: {result['total_duration']:.2f}s")
                    
                    if first_seg['start'] > 1.0:
                        print(f"  [WARN] First segment starts late ({first_seg['start']:.2f}s)")
                    
                    if abs(last_seg['end'] - result['total_duration']) > 2.0:
                        print(f"  [WARN] Last segment ends at {last_seg['end']:.2f}s, but total duration is {result['total_duration']:.2f}s")
                    else:
                        print(f"  [OK] Timestamps cover full duration")
                
                return timestamp_valid
            else:
                print("[WARN] Chunking info not in result (may be expected for short files)")
                # Still validate timestamps
                timestamp_valid = validate_timestamps(result, audio_file)
                return timestamp_valid
        else:
            print("\nStep 1: Testing without chunking (short file)...")
            result = transcribe(audio_file, enable_chunking=False)
            
            if "chunking" not in result:
                print("[OK] No chunking used (as expected for short file)")
            else:
                print("[WARN] Chunking info present for short file")
            
            # Validate timestamps
            print("\nStep 2: Validating timestamps...")
            timestamp_valid = validate_timestamps(result, audio_file)
            return timestamp_valid
        
    except Exception as e:
        print(f"[FAIL] Chunking test failed: {e}")
        logger.exception("Error details:")
        return False


def test_memory_management():
    """Test memory management functionality."""
    print("\n" + "=" * 60)
    print("Day 3 Test: Memory Management")
    print("=" * 60)
    
    try:
        print("\nStep 1: Getting model info before clear...")
        info_before = get_model_info()
        print(f"  Model loaded: {info_before['loaded']}")
        
        print("\nStep 2: Clearing model cache...")
        clear_model_cache()
        
        print("\nStep 3: Getting model info after clear...")
        info_after = get_model_info()
        print(f"  Model loaded: {info_after['loaded']}")
        
        if not info_after['loaded']:
            print("[OK] Model cache cleared successfully")
        else:
            print("[WARN] Model still appears loaded (may reload on next use)")
        
        print("\nStep 4: Reloading model...")
        model = _load_whisper_model()
        if model is not None:
            print("[OK] Model reloaded successfully")
            return True
        else:
            print("[FAIL] Model reload failed")
            return False
        
    except Exception as e:
        print(f"[FAIL] Memory management test failed: {e}")
        logger.exception("Error details:")
        return False


def test_complete_pipeline(test_video_url: str = None):
    """
    Test complete pipeline: YouTube download -> Audio extraction -> Transcription.
    
    Args:
        test_video_url: Optional YouTube URL. If not provided, uses default short video.
    """
    print("\n" + "=" * 60)
    print("Day 3 Test: Complete Pipeline")
    print("=" * 60)
    
    # Use a short test video (1-2 minutes) for faster testing
    # Default: Very short video (~19 seconds) for quick testing
    # You can pass a custom URL or change the default below
    if test_video_url is None:
        # Default short video options:
        # Option 1: Very short (~19 seconds) - fastest testing
        test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # "Me at the zoo"
        
        # Option 2: For 1-2 minute videos, uncomment one of these:
        # test_url = "https://www.youtube.com/watch?v=YQHsXMglC9A"  # Adele - Hello
        # test_url = "https://youtube.com/shorts/xCIshTdheOY?si=Z5FUxhqSJXe6hDtp"  # Luis Fonsi - Despacito
        # Or provide your own 1-2 minute YouTube video URL here
    else:
        test_url = test_video_url
        print(f"[INFO] Using custom test video URL: {test_url}")
    
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test"
    
    try:
        print(f"\nTest URL: {test_url}")
        print(f"Output directory: {output_dir}")
        
        print("\nStep 1: Downloading and extracting audio...")
        pipeline_result = process_video(
            test_url,
            output_dir,
            normalize_audio=False,
            sample_rate=16000
        )
        
        if pipeline_result["status"] != "success":
            error_msg = pipeline_result.get('message', 'Unknown error')
            # Check if it's a network/HTTP error (YouTube API issues are common)
            error_lower = error_msg.lower()
            is_network_error = (
                "network" in error_lower or 
                "getaddrinfo" in error_lower or 
                "connection" in error_lower or
                "http error" in error_lower or
                "bad request" in error_lower or
                "urlopen" in error_lower or
                "timeout" in error_lower
            )
            if is_network_error:
                print(f"[SKIP] Pipeline test skipped due to network/API issue: {error_msg}")
                print("  This is expected if internet is not available or YouTube API has issues.")
                print("  Transcription tests will use existing audio files if available.")
                return None  # Return None to indicate skip, not failure
            else:
                print(f"[FAIL] Pipeline failed: {error_msg}")
                return False
        
        wav_audio = Path(pipeline_result["wav_audio"])
        print(f"[OK] Audio extracted: {wav_audio.name}")
        
        print("\nStep 2: Transcribing audio...")
        transcription = transcribe(wav_audio, enable_chunking=False)
        
        if not transcription.get("full_text"):
            print("[WARN] Transcription text is empty")
        else:
            print(f"[OK] Transcription complete!")
            print(f"  Language: {transcription['language']}")
            print(f"  Text length: {len(transcription['full_text'])} characters")
            print(f"  Segments: {transcription['num_segments']}")
            print(f"  Sample: {transcription['full_text'][:150]}...")
        
        return True
        
    except Exception as e:
        error_msg = str(e).lower()
        # Check if it's a network/HTTP error
        is_network_error = (
            "network" in error_msg or 
            "getaddrinfo" in error_msg or 
            "connection" in error_msg or 
            "urlopen" in error_msg or
            "http error" in error_msg or
            "bad request" in error_msg or
            "httperror" in error_msg or
            "timeout" in error_msg
        )
        if is_network_error:
            print(f"[SKIP] Pipeline test skipped due to network/API issue: {e}")
            print("  This is expected if internet is not available or YouTube API has issues.")
            print("  Transcription tests will use existing audio files if available.")
            return None  # Return None to indicate skip, not failure
        else:
            print(f"[FAIL] Complete pipeline test failed: {e}")
            logger.exception("Error details:")
            return False


def main():
    """Run all Day 3 tests."""
    print("\n" + "=" * 60)
    print("D-MRSCE Day 3: Whisper ASR Transcription Tests")
    print("Developer 2: YouTube + Speech Pipeline")
    print("=" * 60)
    
    results = {}
    
    # Test 1: Model Loading
    results["Model Loading"] = test_model_loading()
    
    # Test 2: Get a test audio file (try to download new or use existing)
    test_audio = None
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test"
    base_dir = Path(__file__).parent.parent.parent
    
    # Option: Force download new video (set to True to always download fresh)
    # Set to True to download new video even if old files exist
    FORCE_NEW_DOWNLOAD = True  # Changed to True to download new short video
    
    if not FORCE_NEW_DOWNLOAD:
        # Try to find existing WAV file in multiple locations
        search_locations = [
            output_dir / "processed",
            output_dir / "raw",
            output_dir,
            base_dir / "data" / "youtube",
            base_dir / "data",
        ]
        
        wav_files = []
        for location in search_locations:
            if location.exists():
                found = list(location.glob("*.wav"))
                if found:
                    wav_files.extend(found)
                    print(f"\n[INFO] Found {len(found)} WAV file(s) in: {location}")
        
        # Also check for other audio formats that can be converted
        audio_extensions = [".mp3", ".m4a", ".mp4", ".webm", ".ogg", ".flac"]
        for location in search_locations:
            if location.exists():
                for ext in audio_extensions:
                    found = list(location.glob(f"*{ext}"))
                    if found:
                        print(f"[INFO] Found {len(found)} {ext} file(s) in: {location}")
                        # Use first audio file found
                        if not wav_files:
                            test_audio = found[0]
                            print(f"[INFO] Will convert {test_audio.name} to WAV for testing")
                            break
        
        if wav_files:
            test_audio = wav_files[0]
            print(f"\n[INFO] Using existing audio file: {test_audio.name}")
            print(f"  Note: To download a new video, set FORCE_NEW_DOWNLOAD = True in test file")
    
    if not test_audio:
        print("\n[INFO] No existing audio file found. Attempting to download from YouTube...")
        # Run pipeline test to get audio file (may fail due to network)
        pipeline_result = test_complete_pipeline()
        results["Complete Pipeline"] = pipeline_result
        
        # Try to find the created file (check all locations, get most recent)
        search_locations = [
            output_dir / "processed",
            output_dir / "raw",
            output_dir,
            base_dir / "data" / "youtube",
            base_dir / "data",
        ]
        for location in search_locations:
            if location.exists():
                found = list(location.glob("*.wav"))
                if found:
                    # Get the most recently created file (newly downloaded)
                    test_audio = max(found, key=lambda p: p.stat().st_mtime)
                    print(f"[INFO] Found newly downloaded file: {test_audio.name}")
                    break
    
    # Test 3: Basic Transcription
    if test_audio:
        # If test_audio is not WAV, convert it first
        if test_audio.suffix.lower() != ".wav":
            print(f"\n[INFO] Converting {test_audio.suffix} to WAV format...")
            try:
                from app.ml.youtube.audio_extractor import extract_wav
                wav_output = output_dir / "processed" / (test_audio.stem + ".wav")
                wav_output.parent.mkdir(parents=True, exist_ok=True)
                test_audio = extract_wav(test_audio, wav_output, sample_rate=16000)
                print(f"[OK] Converted to WAV: {test_audio.name}")
            except Exception as e:
                print(f"[WARN] Could not convert audio file: {e}")
                print("[SKIP] Basic Transcription test (audio conversion failed)")
                results["Basic Transcription"] = None
                test_audio = None
        
        if test_audio:
            results["Basic Transcription"] = test_basic_transcription(test_audio)
    else:
        print("\n[SKIP] Basic Transcription test (no audio file available)")
        print("  To test transcription, place a WAV/MP3/MP4 file in data/youtube/test/")
        results["Basic Transcription"] = None
    
    # Test 4: Structured Output
    if test_audio:
        results["Structured Output"] = test_structured_output(test_audio)
    else:
        print("\n[SKIP] Structured Output test (no audio file)")
        results["Structured Output"] = None
    
    # Test 5: Chunking Strategy
    if test_audio:
        results["Chunking Strategy"] = test_chunking_strategy(test_audio)
    else:
        print("\n[SKIP] Chunking Strategy test (no audio file)")
        results["Chunking Strategy"] = None
    
    # Test 6: Memory Management
    results["Memory Management"] = test_memory_management()
    
    # Print summary
    print("\n" + "=" * 60)
    print("Day 3 Test Results Summary")
    print("=" * 60)
    
    all_passed = True
    has_failures = False
    skipped_count = 0
    
    for test_name, result in results.items():
        if result is None:
            status = "[SKIP]"
            skipped_count += 1
        elif result:
            status = "[PASS]"
        else:
            status = "[FAIL]"
            has_failures = True
            all_passed = False
        
        print(f"{test_name}: {status}")
    
    print("=" * 60)
    
    # Summary
    passed_count = sum(1 for r in results.values() if r is True)
    failed_count = sum(1 for r in results.values() if r is False)
    
    print(f"\nSummary: {passed_count} passed, {failed_count} failed, {skipped_count} skipped")
    
    if all_passed and skipped_count == 0:
        print("\n[SUCCESS] All Day 3 tests PASSED!")
        print("  Whisper transcription pipeline is working correctly.")
    elif all_passed and skipped_count > 0:
        print("\n[SUCCESS] All runnable Day 3 tests PASSED!")
        print("  Some tests were skipped (likely due to network/unavailable resources).")
        print("  Core Whisper functionality is working correctly.")
    elif not has_failures:
        print("\n[SUCCESS] All tests completed!")
        print("  No failures detected. Some tests were skipped.")
    else:
        print("\n[WARNING] Some Day 3 tests FAILED!")
        print("  Please review the failures above.")
        print("  Note: Network-related failures are expected if internet is unavailable.")
    
    # Return success if no actual failures (only skips)
    return 0 if not has_failures else 1


if __name__ == "__main__":
    exit(main())

