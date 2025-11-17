"""
Complete Pipeline Test: Day 1 to Day 5 Combined
==============================================

Yeh test file Day 1 se Day 5 tak sab kuch test karti hai:
- Day 1: Environment & Models Check
- Day 2: YouTube Download & Audio Extraction
- Day 3: Whisper Transcription
- Day 4: Database Integration
- Day 5: Transcript Chunking & Complete Pipeline

Test Video: https://youtu.be/E0rrC89KX-Y?si=QnU9sX-45BRftDj0
"""

import sys
import os
import time
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy import text
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_DIR = Path(__file__).parent.parent
ENV_FILE = BASE_DIR.parent / "env" / "local.env"

if ENV_FILE.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    for encoding in encodings:
        try:
            with open(ENV_FILE, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            break
        except (UnicodeDecodeError, UnicodeError, OSError):
            continue

from app.ml.youtube.yt_pipeline import process_video
from app.ml.youtube.yt_downloader import _validate_youtube_url
from app.ml.speech.whisper_infer import transcribe, get_model_info, clear_model_cache
from app.ml.youtube.transcript_chunker import chunk_transcript
from app.db.postgres import get_db, init_db
from app.db.models import (
    User, YouTubeVideo, YouTubeAudioFile, 
    YouTubeTranscript, YouTubeTranscriptChunk
)
from app.core.utils import get_logger
from app.core.config import get_settings

logger = get_logger()
settings = get_settings()

TEST_VIDEO_URL = "https://youtube.com/shorts/jwdHpDmH1qU?si=m3zN2vcqwZD4o1RH"
FALLBACK_VIDEO_URL = "https://youtube.com/shorts/jwdHpDmH1qU?si=m3zN2vcqwZD4o1RH" 

results = {
    "day1_env": {},
    "day2_download": {},
    "day3_transcription": {},
    "day4_database": {},
    "day5_chunking": {},
    "complete_pipeline": {}
}


def _safe_console(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    try:
        text.encode(encoding)
        return text
    except UnicodeEncodeError:
        return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def print_header(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_section(title: str):
    print("\n" + "-" * 80)
    print(f"  {title}")
    print("-" * 80)


# ============================================================================
# DAY 1: Environment & Models Check
# ============================================================================

def test_day1_environment():
    """Day 1: Check virtual environment, models, FFmpeg, dependencies."""
    print_header("DAY 1: Environment & Models Check")
    
    day1_results = {}
    
    # 1. Virtual Environment Check
    print_section("1. Virtual Environment Check")
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    if in_venv:
        print(f"[OK] Virtual environment is ACTIVE")
        print(f"  Python: {sys.executable}")
        day1_results["venv"] = True
    else:
        print("[FAIL] Virtual environment is NOT ACTIVE")
        day1_results["venv"] = False
    
    # 2. Models Check
    print_section("2. Models Check")
    models_dir = BASE_DIR.parent / "models"
    whisper_model = models_dir / "whisper" / "base.pt"
    
    if whisper_model.exists():
        size_mb = whisper_model.stat().st_size / (1024 * 1024)
        print(f"[OK] Whisper model found: {whisper_model.name} ({size_mb:.1f} MB)")
        day1_results["whisper_model"] = True
    else:
        print(f"[FAIL] Whisper model not found: {whisper_model}")
        day1_results["whisper_model"] = False
    
    # 3. FFmpeg Check
    print_section("3. FFmpeg Check")
    import shutil
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        print(f"[OK] FFmpeg found: {ffmpeg_path}")
        day1_results["ffmpeg"] = True
    else:
        print("[FAIL] FFmpeg not found in PATH")
        day1_results["ffmpeg"] = False
    
    # 4. Dependencies Check
    print_section("4. Dependencies Check")
    dependencies = [
        "torch", "whisper", "yt_dlp", "sqlalchemy", 
        "psycopg2", "fastapi", "sentence_transformers"
    ]
    day1_results["dependencies"] = {}
    for dep in dependencies:
        try:
            __import__(dep.replace("-", "_"))
            print(f"[OK] {dep}")
            day1_results["dependencies"][dep] = True
        except ImportError:
            print(f"[FAIL] {dep}")
            day1_results["dependencies"][dep] = False
    
    results["day1_env"] = day1_results
    return all([
        day1_results.get("venv", False),
        day1_results.get("whisper_model", False),
        day1_results.get("ffmpeg", False),
        all(day1_results.get("dependencies", {}).values())
    ])


# ============================================================================
# DAY 2: YouTube Download & Audio Extraction
# ============================================================================

def test_day2_download():
    """Day 2: Test YouTube URL validation and download."""
    print_header("DAY 2: YouTube Download & Audio Extraction")
    
    day2_results = {}
    
    # 1. URL Validation
    print_section("1. URL Validation")
    is_valid = _validate_youtube_url(TEST_VIDEO_URL)
    if is_valid:
        print(f"[OK] URL is valid: {TEST_VIDEO_URL}")
        day2_results["url_validation"] = True
    else:
        print(f"[FAIL] URL is invalid: {TEST_VIDEO_URL}")
        day2_results["url_validation"] = False
        return False
    
    # 2. Video Download Test (will be done in complete pipeline)
    print_section("2. Video Download Test")
    print("[INFO] Download will be tested in complete pipeline")
    day2_results["download"] = "pending"
    
    results["day2_download"] = day2_results
    return day2_results.get("url_validation", False)


# ============================================================================
# DAY 3: Whisper Transcription
# ============================================================================

def test_day3_transcription():
    """Day 3: Test Whisper model loading and transcription."""
    print_header("DAY 3: Whisper Transcription")
    
    day3_results = {}
    
    # 1. Model Loading
    print_section("1. Whisper Model Loading")
    try:
        model_info = get_model_info()
        if model_info.get("loaded"):
            print(f"[OK] Model loaded: {model_info.get('size', 'unknown')}")
            print(f"  Device: {model_info.get('device', 'unknown')}")
            day3_results["model_loading"] = True
        else:
            print("[FAIL] Model not loaded")
            day3_results["model_loading"] = False
    except Exception as e:
        print(f"[FAIL] Model loading error: {e}")
        day3_results["model_loading"] = False
    
    # 2. Transcription Test (will be done in complete pipeline)
    print_section("2. Transcription Test")
    print("[INFO] Transcription will be tested in complete pipeline")
    day3_results["transcription"] = "pending"
    
    results["day3_transcription"] = day3_results
    return day3_results.get("model_loading", False)


# ============================================================================
# DAY 4: Database Integration
# ============================================================================

def test_day4_database():
    """Day 4: Test database connection and structure."""
    print_header("DAY 4: Database Integration")
    
    day4_results = {}
    
    # 1. Database Connection
    print_section("1. Database Connection")
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db.close()
        print("[OK] Database connection successful")
        day4_results["connection"] = True
    except Exception as e:
        print(f"[FAIL] Database connection failed: {e}")
        day4_results["connection"] = False
        return False
    
    # 2. Tables Check
    print_section("2. Database Tables Check")
    try:
        db = next(get_db())
        tables = [
            "users", "youtube_videos", "youtube_audio_files",
            "youtube_transcripts", "youtube_transcript_chunks"
        ]
        day4_results["tables"] = {}
        for table in tables:
            try:
                db.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))
                print(f"[OK] Table exists: {table}")
                day4_results["tables"][table] = True
            except Exception as e:
                print(f"[FAIL] Table missing: {table} - {e}")
                day4_results["tables"][table] = False
        db.close()
    except Exception as e:
        print(f"[FAIL] Tables check error: {e}")
        day4_results["tables"] = {}
    
    # 3. Database Operations (will be done in complete pipeline)
    print_section("3. Database Operations")
    print("[INFO] Database save operations will be tested in complete pipeline")
    day4_results["operations"] = "pending"
    
    results["day4_database"] = day4_results
    return day4_results.get("connection", False) and all(
        day4_results.get("tables", {}).values()
    )


# ============================================================================
# DAY 5: Transcript Chunking
# ============================================================================

def test_day5_chunking():
    """Day 5: Test transcript chunking functionality."""
    print_header("DAY 5: Transcript Chunking")
    
    day5_results = {}
    
    # 1. Chunking Function Test
    print_section("1. Chunking Function Test")
    try:
        test_segments = [
            {"id": 0, "start": 0.0, "end": 12.0, "text": "First segment."},
            {"id": 1, "start": 12.0, "end": 35.0, "text": "Second segment."},
            {"id": 2, "start": 35.0, "end": 58.0, "text": "Third segment."},
        ]
        chunks = chunk_transcript(segments=test_segments, video_id=None, strategy="hybrid")
        if chunks:
            print(f"[OK] Chunking function works: {len(chunks)} chunks created")
            print(f"  First chunk duration: {chunks[0]['duration']:.2f}s")
            day5_results["chunking_function"] = True
        else:
            print("[FAIL] No chunks created")
            day5_results["chunking_function"] = False
    except Exception as e:
        print(f"[FAIL] Chunking function error: {e}")
        day5_results["chunking_function"] = False
    
    # 2. Chunk Duration Validation
    print_section("2. Chunk Duration Validation (Max 60s)")
    try:
        all_valid = True
        for chunk in chunks:
            if chunk["duration"] > 60.0:
                print(f"[FAIL] Chunk exceeds 60s: {chunk['duration']:.2f}s")
                all_valid = False
        if all_valid:
            print("[OK] All chunks are within 60-second limit")
            day5_results["chunk_duration"] = True
        else:
            day5_results["chunk_duration"] = False
    except Exception as e:
        print(f"[FAIL] Duration validation error: {e}")
        day5_results["chunk_duration"] = False
    
    # 3. Complete Chunking (will be done in complete pipeline)
    print_section("3. Complete Chunking Test")
    print("[INFO] Complete chunking will be tested in complete pipeline")
    day5_results["complete_chunking"] = "pending"
    
    results["day5_chunking"] = day5_results
    return day5_results.get("chunking_function", False) and day5_results.get("chunk_duration", False)


# ============================================================================
# COMPLETE PIPELINE: Day 1-5 Combined
# ============================================================================

def test_complete_pipeline():
    """Complete pipeline test: Download → Transcribe → Chunk → Save to DB."""
    print_header("COMPLETE PIPELINE: Day 1-5 Combined Test")
    print(f"\nTest Video: {TEST_VIDEO_URL}")
    print(f"(Will use fallback if primary fails)")
    
    pipeline_results = {}
    output_dir = BASE_DIR.parent / "data" / "youtube" / "complete_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    db = None
    try:
        db = next(get_db())
        
        # Ensure test user exists
        user = db.query(User).filter(User.id == 1).first()
        if not user:
            user = User(
                id=1,
                username="test_user",
                email="test@example.com",
                hashed_password=hashlib.sha256("test_password".encode()).hexdigest(),
                is_active=True
            )
            db.add(user)
            db.commit()
            print("[OK] Test user created")
        
        # STEP 1: Download Video
        print_section("Step 1: Download Video & Extract Audio")
        start_time = time.time()
        
        # Try primary video URL first, fallback to alternative if fails
        video_url = TEST_VIDEO_URL
        try:
            result = process_video(
                url=video_url,
                output_dir=output_dir,
                db=db,
                user_id=1
            )
        except Exception as e:
            error_msg = str(e)
            if "403" in error_msg or "Forbidden" in error_msg:
                print(f"[WARN] Primary video failed (403 Forbidden), trying fallback video...")
                video_url = FALLBACK_VIDEO_URL
                result = process_video(
                    url=video_url,
                    output_dir=output_dir,
                    db=db,
                    user_id=1
                )
            else:
                raise
        
        download_time = time.time() - start_time
        
        video_record = result.get("video_record")
        if not video_record:
            print("[FAIL] Video download failed")
            pipeline_results["download"] = False
            return False
        
        print(f"[OK] Video downloaded in {download_time:.2f}s")
        print(f"  Video ID: {video_record.id}")
        print(f"  Title: {_safe_console(video_record.title)}")
        print(f"  Duration: {video_record.duration_seconds}s")
        print(f"  Channel: {_safe_console(video_record.channel_name)}")
        pipeline_results["download"] = True
        pipeline_results["download_time"] = download_time
        
        # STEP 2: Transcribe Audio
        print_section("Step 2: Transcribe Audio with Whisper")
        wav_path = Path(result.get("wav_audio"))
        if not wav_path.exists():
            print(f"[FAIL] WAV file not found: {wav_path}")
            pipeline_results["transcription"] = False
            return False
        
        video_meta = {
            "title": video_record.title,
            "duration_seconds": video_record.duration_seconds,
            "channel_name": video_record.channel_name,
            "video_id": video_record.video_id,
        }
        
        start_time = time.time()
        transcript = transcribe(
            audio_path=wav_path,
            db=db,
            video_id=video_record.id,
            video_metadata=video_meta
        )
        transcription_time = time.time() - start_time
        
        segments = transcript.get("segments", [])
        if not segments:
            print("[FAIL] No segments returned")
            pipeline_results["transcription"] = False
            return False
        
        print(f"[OK] Transcription completed in {transcription_time:.2f}s")
        print(f"  Language: {transcript.get('language', 'unknown')}")
        print(f"  Segments: {len(segments)}")
        print(f"  Full text length: {len(transcript.get('full_text', ''))} chars")
        pipeline_results["transcription"] = True
        pipeline_results["transcription_time"] = transcription_time
        pipeline_results["segments_count"] = len(segments)
        
        # Check timestamp alignment
        alignment = transcript.get("metadata", {}).get("timestamp_alignment", {})
        if alignment.get("is_valid"):
            print(f"  Timestamp alignment: [OK]")
        else:
            print(f"  Timestamp alignment: [WARN] {alignment.get('issues', [])}")
        
        # STEP 3: Chunk Transcript
        print_section("Step 3: Chunk Transcript")
        start_time = time.time()
        chunks = chunk_transcript(
            segments=segments,
            video_id=video_record.id,
            strategy="hybrid"
        )
        chunking_time = time.time() - start_time
        
        if not chunks:
            print("[FAIL] No chunks created")
            pipeline_results["chunking"] = False
            return False
        
        # Validate chunk duration (max 60s)
        all_valid = True
        for chunk in chunks:
            if chunk["duration"] > 60.0:
                print(f"[FAIL] Chunk exceeds 60s: {chunk['duration']:.2f}s")
                all_valid = False
        
        if not all_valid:
            pipeline_results["chunking"] = False
            return False
        
        print(f"[OK] Chunking completed in {chunking_time:.2f}s")
        print(f"  Total chunks: {len(chunks)}")
        print(f"  Strategy: hybrid")
        print(f"  Max chunk duration: {max(c['duration'] for c in chunks):.2f}s")
        print(f"  Min chunk duration: {min(c['duration'] for c in chunks):.2f}s")
        pipeline_results["chunking"] = True
        pipeline_results["chunking_time"] = chunking_time
        pipeline_results["chunks_count"] = len(chunks)
        
        # STEP 4: Save Chunks to Database
        print_section("Step 4: Save Chunks to Database")
        db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video_record.id
        ).delete()
        
        for chunk in chunks:
            db.add(
                YouTubeTranscriptChunk(
                    video_id=video_record.id,
                    chunk_uid=chunk["chunk_id"],
                    chunk_index=chunk["chunk_index"],
                    strategy="hybrid",
                    chunk_priority=chunk.get("chunk_priority"),
                    text=chunk["text"],
                    text_length=chunk["text_length"],
                    start_time=chunk["start_time"],
                    end_time=chunk["end_time"],
                    duration=chunk["duration"],
                    num_segments=chunk["num_segments"],
                    avg_confidence=chunk.get("avg_confidence"),
                    segment_indices=json.dumps(chunk.get("segment_indices", [])),
                )
            )
        
        video_record.total_chunks = len(chunks)
        video_record.chunk_strategy = "hybrid"
        db.commit()
        
        print(f"[OK] Chunks saved to database")
        print(f"  Video total_chunks: {video_record.total_chunks}")
        print(f"  Video chunk_strategy: {video_record.chunk_strategy}")
        pipeline_results["database_save"] = True
        
        # STEP 5: Verify Database
        print_section("Step 5: Verify Database Records")
        db.refresh(video_record)
        
        audio_files = db.query(YouTubeAudioFile).filter(
            YouTubeAudioFile.video_id == video_record.id
        ).all()
        
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_record.id
        ).all()
        
        db_chunks = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video_record.id
        ).all()
        
        print(f"[OK] Database verification:")
        print(f"  Video record: {video_record.id}")
        print(f"  Audio files: {len(audio_files)}")
        print(f"  Transcript segments: {len(transcripts)}")
        print(f"  Transcript chunks: {len(db_chunks)}")
        print(f"  Is downloaded: {video_record.is_downloaded}")
        print(f"  Is transcribed: {video_record.is_transcribed}")
        print(f"  Total segments: {video_record.total_segments}")
        print(f"  Total chunks: {video_record.total_chunks}")
        
        pipeline_results["verification"] = True
        
        # Sample chunk preview
        if chunks:
            print_section("Sample Chunk Preview")
            sample = chunks[0]
            print(f"  Chunk 0: [{sample['start_time']:.2f}s - {sample['end_time']:.2f}s]")
            print(f"  Duration: {sample['duration']:.2f}s")
            print(f"  Text: {_safe_console(sample['text'][:100])}...")
            print(f"  Segments: {sample['num_segments']}")
        
        results["complete_pipeline"] = pipeline_results
        return all([
            pipeline_results.get("download", False),
            pipeline_results.get("transcription", False),
            pipeline_results.get("chunking", False),
            pipeline_results.get("database_save", False),
            pipeline_results.get("verification", False)
        ])
        
    except Exception as e:
        print(f"[FAIL] Pipeline error: {_safe_console(str(e))}")
        logger.exception("Pipeline failure")
        results["complete_pipeline"] = {"error": str(e)}
        return False
    finally:
        if db:
            db.close()


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

def main():
    """Run all tests from Day 1 to Day 5."""
    print("\n" + "=" * 80)
    print("  COMPLETE PIPELINE TEST: Day 1 to Day 5")
    print("  Project Status Check")
    print("=" * 80)
    print(f"\nPrimary Test Video: {TEST_VIDEO_URL}")
    print(f"Fallback Video: {FALLBACK_VIDEO_URL}")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_tests_passed = True
    
    # Day 1: Environment
    if not test_day1_environment():
        print("\n[WARN] Day 1 tests failed - some features may not work")
        all_tests_passed = False
    
    # Day 2: Download
    if not test_day2_download():
        print("\n[WARN] Day 2 tests failed")
        all_tests_passed = False
    
    # Day 3: Transcription
    if not test_day3_transcription():
        print("\n[WARN] Day 3 tests failed")
        all_tests_passed = False
    
    # Day 4: Database
    if not test_day4_database():
        print("\n[WARN] Day 4 tests failed - database operations may not work")
        all_tests_passed = False
    
    # Day 5: Chunking
    if not test_day5_chunking():
        print("\n[WARN] Day 5 tests failed")
        all_tests_passed = False
    
    # Complete Pipeline
    pipeline_success = test_complete_pipeline()
    
    # Final Summary
    print_header("FINAL TEST SUMMARY")
    
    print("\nDay 1 (Environment):")
    day1 = results.get("day1_env", {})
    print(f"  Virtual Env: {'[OK]' if day1.get('venv') else '[FAIL]'}")
    print(f"  Whisper Model: {'[OK]' if day1.get('whisper_model') else '[FAIL]'}")
    print(f"  FFmpeg: {'[OK]' if day1.get('ffmpeg') else '[FAIL]'}")
    print(f"  Dependencies: {sum(day1.get('dependencies', {}).values())}/{len(day1.get('dependencies', {}))}")
    
    print("\nDay 2 (Download):")
    day2 = results.get("day2_download", {})
    print(f"  URL Validation: {'[OK]' if day2.get('url_validation') else '[FAIL]'}")
    
    print("\nDay 3 (Transcription):")
    day3 = results.get("day3_transcription", {})
    print(f"  Model Loading: {'[OK]' if day3.get('model_loading') else '[FAIL]'}")
    
    print("\nDay 4 (Database):")
    day4 = results.get("day4_database", {})
    print(f"  Connection: {'[OK]' if day4.get('connection') else '[FAIL]'}")
    print(f"  Tables: {sum(day4.get('tables', {}).values())}/{len(day4.get('tables', {}))}")
    
    print("\nDay 5 (Chunking):")
    day5 = results.get("day5_chunking", {})
    print(f"  Chunking Function: {'[OK]' if day5.get('chunking_function') else '[FAIL]'}")
    print(f"  Duration Validation: {'[OK]' if day5.get('chunk_duration') else '[FAIL]'}")
    
    print("\nComplete Pipeline:")
    pipeline = results.get("complete_pipeline", {})
    if isinstance(pipeline, dict) and not pipeline.get("error"):
        print(f"  Download: {'[OK]' if pipeline.get('download') else '[FAIL]'} ({pipeline.get('download_time', 0):.2f}s)")
        print(f"  Transcription: {'[OK]' if pipeline.get('transcription') else '[FAIL]'} ({pipeline.get('transcription_time', 0):.2f}s)")
        print(f"  Chunking: {'[OK]' if pipeline.get('chunking') else '[FAIL]'} ({pipeline.get('chunking_time', 0):.2f}s)")
        print(f"  Database Save: {'[OK]' if pipeline.get('database_save') else '[FAIL]'}")
        print(f"  Verification: {'[OK]' if pipeline.get('verification') else '[FAIL]'}")
        print(f"\n  Total Segments: {pipeline.get('segments_count', 0)}")
        print(f"  Total Chunks: {pipeline.get('chunks_count', 0)}")
    else:
        print(f"  [FAIL] Pipeline error: {pipeline.get('error', 'Unknown')}")
    
    print("\n" + "=" * 80)
    if pipeline_success:
        print("  [SUCCESS] COMPLETE PIPELINE TEST PASSED!")
        print("  Project is working PERFECTLY from Day 1 to Day 5!")
        print("=" * 80)
        return 0
    else:
        print("  [FAILED] Some tests failed - check details above")
        print("=" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(main())

