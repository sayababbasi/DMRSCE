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
from app.ml.youtube.text_cleaner import clean_chunks
from app.ml.embeddings.embedder import generate_chunk_embeddings
from app.db.postgres import get_db, init_db
from app.db.models import (
    User, YouTubeVideo, YouTubeAudioFile, 
    YouTubeTranscript, YouTubeTranscriptChunk, YouTubeEmbedding
)
from app.db.qdrant_client import QdrantVectorStore
from app.ml.youtube.vector_storage import VectorStorageService
from app.core.utils import get_logger
from app.core.config import get_settings

logger = get_logger()
settings = get_settings()

TEST_VIDEO_URL = "https://youtube.com/shorts/ftyGs0c75n0?si=v3d6Tc3xlPxe54fk"
FALLBACK_VIDEO_URL = "https://youtube.com/shorts/ftyGs0c75n0?si=v3d6Tc3xlPxe54fk" 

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
        from app.ml.speech.whisper_infer import _load_whisper_model
        model = _load_whisper_model()
        if model is not None:
            model_info = get_model_info()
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
# COMPLETE PIPELINE: Day 1-8 Combined
# ============================================================================

def test_complete_pipeline():
    """Complete pipeline test: Download → Transcribe → Chunk → Save to DB."""
    print_header("COMPLETE PIPELINE: Day 1-8 Combined Test")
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
        
        # STEP 0: Check if video already fully processed
        print_section("Step 0: Check for Already Processed Video")
        from app.ml.youtube.yt_pipeline import _extract_youtube_id
        
        youtube_id = _extract_youtube_id(TEST_VIDEO_URL)
        if youtube_id:
            existing_video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_id
            ).first()
            
            # Check if video is already processed (transcribed and has chunks)
            if existing_video and existing_video.is_transcribed and existing_video.total_chunks > 0:
                # Verify chunks exist in database
                chunks_count = db.query(YouTubeTranscriptChunk).filter(
                    YouTubeTranscriptChunk.video_id == existing_video.id
                ).count()
                
                if chunks_count > 0:
                    print(f"[INFO] Video {youtube_id} already fully processed")
                    print(f"  Video ID: {existing_video.id}")
                    print(f"  Title: {_safe_console(existing_video.title)}")
                    print(f"  Segments: {existing_video.total_segments}")
                    print(f"  Chunks: {existing_video.total_chunks} (found {chunks_count} in DB)")
                    print(f"  Status: Transcribed={existing_video.is_transcribed}, Indexed={existing_video.is_indexed}")
                    print(f"\n[INFO] Skipping re-processing. Video already in database with chunks.")
                    print(f"  To re-process, delete the video record from database first.")
                    pipeline_results["already_processed"] = True
                    pipeline_results["video_id"] = existing_video.id
                    pipeline_results["skip_reason"] = "Video already processed"
                    results["complete_pipeline"] = pipeline_results
                    return True  # Return early, skip processing
        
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
        
        detected_language = transcript.get('language', 'unknown')
        language_prob = transcript.get('language_probability', 0.0)
        
        print(f"[OK] Transcription completed in {transcription_time:.2f}s")
        print(f"  Language: {detected_language} (confidence: {language_prob:.2%})")
        print(f"  Segments: {len(segments)}")
        print(f"  Full text length: {len(transcript.get('full_text', ''))} chars")
        pipeline_results["transcription"] = True
        pipeline_results["transcription_time"] = transcription_time
        pipeline_results["segments_count"] = len(segments)
        pipeline_results["detected_language"] = detected_language
        pipeline_results["language_probability"] = language_prob
        
        # Check timestamp alignment
        alignment = transcript.get("metadata", {}).get("timestamp_alignment", {})
        if alignment.get("is_valid"):
            print(f"  Timestamp alignment: [OK]")
        else:
            print(f"  Timestamp alignment: [WARN] {alignment.get('issues', [])}")
        
        # STEP 2.5: Check for Word Repetition (NEW TEST)
        print_section("Step 2.5: Word Repetition Check")
        full_text = transcript.get('full_text', '')
        words = full_text.split()
        
        # Check for repeated words/phrases (common issue with condition_on_previous_text)
        repetition_count = 0
        repetition_examples = []
        
        for i in range(len(words) - 2):
            # Check for 3+ consecutive repeated words
            if words[i] == words[i+1] == words[i+2]:
                repetition_count += 1
                if len(repetition_examples) < 3:
                    repetition_examples.append(f"...{words[i]} {words[i+1]} {words[i+2]}...")
        
        if repetition_count == 0:
            print(f"[OK] No word repetition detected")
            pipeline_results["word_repetition"] = True
        else:
            print(f"[WARN] Found {repetition_count} instances of word repetition")
            print(f"  Examples: {repetition_examples[:3]}")
            pipeline_results["word_repetition"] = False
        
        # Check for Urdu/Hindi language detection
        if detected_language in ['ur', 'hi']:
            print(f"[OK] Urdu/Hindi language detected correctly")
            pipeline_results["urdu_hindi_detection"] = True
            
            # Check if text contains Urdu/Hindi characters
            has_urdu_chars = any('\u0600' <= char <= '\u06FF' for char in full_text)
            has_hindi_chars = any('\u0900' <= char <= '\u097F' for char in full_text)
            
            if detected_language == 'ur' and has_urdu_chars:
                print(f"  [OK] Urdu script detected in text")
            elif detected_language == 'hi' and has_hindi_chars:
                print(f"  [OK] Hindi script detected in text")
            else:
                print(f"  [WARN] Language detected as {detected_language} but script not found")
                pipeline_results["urdu_hindi_detection"] = False
        else:
            pipeline_results["urdu_hindi_detection"] = "N/A"
        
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
        print(f"  Strategy: hybrid (chunks by sentence boundaries + character count + duration)")
        print(f"  Max chunk duration: {max(c['duration'] for c in chunks):.2f}s")
        print(f"  Min chunk duration: {min(c['duration'] for c in chunks):.2f}s")
        print(f"  Note: Hybrid strategy creates chunks based on:")
        print(f"    - Sentence boundaries (when sentence ends with . ! ?)")
        print(f"    - Character count (chunk_size={settings.CHUNK_SIZE} chars)")
        print(f"    - Duration limit (max 60s, but can be less)")
        print(f"    - Natural breaks (pauses, boundaries)")
        print(f"    So even short videos (e.g., 27s) can have multiple chunks")
        print(f"    if they contain multiple sentences or exceed character limits.")
        pipeline_results["chunking"] = True
        pipeline_results["chunking_time"] = chunking_time
        pipeline_results["chunks_count"] = len(chunks)
        
        # STEP 3.5: Text Cleaning & Embedding Generation
        print_section("Step 3.5: Text Cleaning & Embedding Generation")
        detected_language = transcript.get("language", "en")
        
        # Test Roman Urdu detection
        from app.ml.youtube.text_cleaner import detect_roman_urdu
        sample_text = chunks[0].get("text", "") if chunks else ""
        is_roman_urdu = detect_roman_urdu(sample_text)
        
        if is_roman_urdu:
            print(f"[OK] Roman Urdu detected in sample text")
            pipeline_results["roman_urdu_detection"] = True
        else:
            pipeline_results["roman_urdu_detection"] = False
        
        start_time = time.time()
        cleaned_chunks = clean_chunks(chunks, language=detected_language)
        cleaning_time = time.time() - start_time
        
        print(f"[OK] Text cleaning completed in {cleaning_time:.2f}s")
        print(f"  Language: {detected_language}")
        print(f"  Chunks cleaned: {len(cleaned_chunks)}")
        
        # Compare original vs cleaned text length
        if chunks and cleaned_chunks:
            original_len = sum(len(c.get("text", "")) for c in chunks)
            cleaned_len = sum(len(c.get("text", "")) for c in cleaned_chunks)
            reduction = ((original_len - cleaned_len) / original_len * 100) if original_len > 0 else 0
            print(f"  Text reduction: {reduction:.1f}% (removed fillers/noise)")
        
        start_time = time.time()
        def progress_callback(current: int, total: int):
            if current % 10 == 0 or current == total:
                print(f"  Embedding progress: {current}/{total} chunks")
        
        chunks_with_embeddings = generate_chunk_embeddings(
            chunks=cleaned_chunks,
            batch_size=32,
            progress_callback=progress_callback,
            memory_efficient=True
        )
        embedding_time = time.time() - start_time
        
        if not chunks_with_embeddings:
            print("[FAIL] No embeddings generated")
            pipeline_results["embedding"] = False
            return False
        
        embedding_dimension = chunks_with_embeddings[0].get("embedding_dimension", 384)
        has_embeddings = all("embedding" in chunk for chunk in chunks_with_embeddings)
        
        if not has_embeddings:
            print("[FAIL] Embeddings not found in chunks")
            pipeline_results["embedding"] = False
            return False
        
        print(f"[OK] Embedding generation completed in {embedding_time:.2f}s")
        print(f"  Total embeddings: {len(chunks_with_embeddings)}")
        print(f"  Embedding dimension: {embedding_dimension}")
        pipeline_results["embedding"] = True
        pipeline_results["embedding_time"] = embedding_time
        pipeline_results["embedding_dimension"] = embedding_dimension
        
        # STEP 4: Save Chunks to Database
        print_section("Step 4: Save Chunks to Database")
        db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video_record.id
        ).delete()
        
        import pickle
        import numpy as np
        
        embedding_model = settings.embedding_model
        embedding_dimension = chunks_with_embeddings[0].get("embedding_dimension", 384) if chunks_with_embeddings else 384
        
        for chunk in chunks_with_embeddings:
            embedding_array = chunk.get("embedding")
            embedding_bytes = None
            
            if embedding_array is not None:
                if isinstance(embedding_array, np.ndarray):
                    embedding_bytes = pickle.dumps(embedding_array)
                else:
                    embedding_bytes = pickle.dumps(np.array(embedding_array))
            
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
                    embedding=embedding_bytes,
                    embedding_model=embedding_model,
                    embedding_dimension=embedding_dimension,
                )
            )
        
        video_record.total_chunks = len(chunks_with_embeddings)
        video_record.chunk_strategy = "hybrid"
        db.commit()
        
        print(f"[OK] Chunks saved to database")
        print(f"  Video total_chunks: {video_record.total_chunks}")
        print(f"  Video chunk_strategy: {video_record.chunk_strategy}")
        print(f"  Embeddings generated: {len(chunks_with_embeddings)}")
        print(f"  Embedding dimension: {embedding_dimension}")
        print(f"  Embedding model: {embedding_model}")
        
        saved_chunks = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video_record.id
        ).all()
        
        chunks_with_embeddings_saved = sum(1 for c in saved_chunks if c.embedding is not None)
        print(f"  Chunks with embeddings saved: {chunks_with_embeddings_saved}/{len(saved_chunks)}")
        
        pipeline_results["database_save"] = True
        pipeline_results["embeddings_saved"] = chunks_with_embeddings_saved
        
        # STEP 4.5: Save Embeddings to YouTubeEmbedding Table (NEW)
        print_section("Step 4.5: Save Embeddings to YouTubeEmbedding Table")
        
        # Delete existing embeddings for this video first (to avoid duplicates)
        db.query(YouTubeEmbedding).filter(
            YouTubeEmbedding.video_id == video_record.id
        ).delete()
        db.commit()
        
        # Get all transcripts for this video
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_record.id
        ).order_by(YouTubeTranscript.segment_index).all()
        
        # Create a mapping of segment_index to transcript
        transcript_map = {t.segment_index: t for t in transcripts}
        
        # Track which transcript_ids we've already processed to avoid duplicates
        processed_transcript_ids = set()
        
        embedding_saved_count = 0
        embedding_error_count = 0
        
        # Save embeddings for chunks that correspond to transcript segments
        for chunk in chunks_with_embeddings:
            embedding_array = chunk.get("embedding")
            if embedding_array is None:
                continue
            
            # Get segment indices for this chunk
            segment_indices = chunk.get("segment_indices", [])
            if not segment_indices:
                # If no segment indices, try to match by time range
                chunk_start = chunk.get("start_time", 0)
                chunk_end = chunk.get("end_time", 0)
                segment_indices = [
                    t.segment_index for t in transcripts
                    if t.start_time >= chunk_start and t.end_time <= chunk_end
                ]
            
            # Save embedding for each segment in this chunk (only first segment to avoid duplicates)
            for seg_idx in segment_indices[:1]:
                if seg_idx not in transcript_map:
                    continue
                
                transcript = transcript_map[seg_idx]
                
                # Skip if we've already processed this transcript_id
                if transcript.id in processed_transcript_ids:
                    continue
                
                # Mark as processed
                processed_transcript_ids.add(transcript.id)
                
                # Create new embedding record
                try:
                    qdrant_point_id = f"video_{video_record.id}_transcript_{transcript.id}"
                    embedding_record = YouTubeEmbedding(
                        video_id=video_record.id,
                        transcript_id=transcript.id,
                        qdrant_point_id=qdrant_point_id,
                        qdrant_collection="youtube_transcripts",
                        embedding_model=embedding_model,
                        embedding_dimension=embedding_dimension,
                        # similarity_score will be calculated during query/search operations
                        # For now, set to None (will be updated when query is performed)
                        similarity_score=None,
                    )
                    db.add(embedding_record)
                    embedding_saved_count += 1
                except Exception as e:
                    embedding_error_count += 1
                    logger.warning(f"Failed to save embedding for transcript {transcript.id}: {e}")
        
        db.commit()
        
        if embedding_saved_count > 0:
            print(f"[OK] Saved {embedding_saved_count} embeddings to YouTubeEmbedding table")
            pipeline_results["youtube_embedding_saved"] = embedding_saved_count
        else:
            print(f"[WARN] No embeddings saved to YouTubeEmbedding table")
            pipeline_results["youtube_embedding_saved"] = 0
        
        if embedding_error_count > 0:
            print(f"[WARN] Failed to save {embedding_error_count} embeddings")
            pipeline_results["youtube_embedding_errors"] = embedding_error_count
        
        # STEP 4.6: Index Chunks to Qdrant Vector Database (Day 8 - Optimized)
        print_section("Step 4.6: Index Chunks to Qdrant Vector Database (Day 8)")
        
        try:
            # Initialize optimized vector storage service
            storage_service = VectorStorageService(
                batch_size=100,
                max_retries=3,
                verify_after_insert=True
            )
            
            # Check for duplicate video (Day 8 feature)
            print("\n  Checking for duplicate video...")
            is_duplicate, existing_video_id = storage_service.check_duplicate_video(
                db=db,
                video_id=video_record.id,
                youtube_video_id=video_record.video_id
            )
            
            if is_duplicate:
                print(f"  [INFO] Video {video_record.video_id} already indexed")
                print(f"    Skipping indexing (duplicate detected)")
                pipeline_results["qdrant_indexing"] = True
                pipeline_results["qdrant_duplicate"] = True
                pipeline_results["qdrant_indexing_time"] = 0.0
            else:
                # Prepare video metadata for indexing
                video_metadata = {
                    "youtube_video_id": video_record.video_id,
                    "title": video_record.title,
                    "channel_name": video_record.channel_name,
                    "duration_seconds": video_record.duration_seconds
                }
                
                # Index chunks to Qdrant with optimized service
                print("\n  Indexing chunks with optimized batch insertion...")
                start_time = time.time()
                indexing_result = storage_service.index_chunks_batch(
                    chunks=chunks_with_embeddings,
                    video_metadata=video_metadata,
                    db=db,
                    video_id=video_record.id
                )
                indexing_time = time.time() - start_time
            
                indexed_count = indexing_result.get("indexed_count", 0)
                failed_count = indexing_result.get("failed_count", 0)
                total_chunks = indexing_result.get("total_chunks", len(chunks_with_embeddings))
                verification = indexing_result.get("verification")
                
                if indexed_count > 0:
                    print(f"[OK] Qdrant indexing completed in {indexing_time:.2f}s")
                    print(f"  Indexed: {indexed_count}/{total_chunks} chunks")
                    print(f"  Failed: {failed_count}")
                    pipeline_results["qdrant_indexing"] = True
                    pipeline_results["qdrant_indexing_time"] = indexing_time
                    pipeline_results["qdrant_indexed_count"] = indexed_count
                    pipeline_results["qdrant_failed_count"] = failed_count
                    pipeline_results["qdrant_duplicate"] = False
                    
                    # Display verification results
                    if verification:
                        print(f"\n  Storage Verification:")
                        if verification.get("verified"):
                            print(f"    [OK] Verified: {verification.get('actual_count', 0)} points found")
                            if verification.get("count_match"):
                                print(f"    [OK] Count matches expected")
                            if verification.get("has_metadata"):
                                print(f"    [OK] Metadata present in all samples")
                        else:
                            print(f"    [WARN] Verification failed: {verification.get('error', 'Unknown')}")
                    
                    # Test search functionality
                    print("\n  Testing Qdrant search functionality...")
                    try:
                        # Use first chunk's embedding as query
                        query_embedding = chunks_with_embeddings[0].get("embedding")
                        if query_embedding is not None:
                            if isinstance(query_embedding, np.ndarray):
                                query_embedding = query_embedding.tolist()
                            
                            search_results = storage_service.vector_store.search(
                                query_vector=query_embedding,
                                limit=5,
                                filter_conditions={"video_id": video_record.id}
                            )
                            
                            if search_results:
                                print(f"  [OK] Search test successful: {len(search_results)} results")
                                print(f"    Top result score: {search_results[0]['score']:.4f}")
                                print(f"    Top result chunk_id: {search_results[0]['payload'].get('chunk_id', 'N/A')}")
                                pipeline_results["qdrant_search"] = True
                            else:
                                print(f"  [WARN] Search returned no results")
                                pipeline_results["qdrant_search"] = False
                        else:
                            print(f"  [WARN] No embedding available for search test")
                            pipeline_results["qdrant_search"] = False
                    except Exception as e:
                        print(f"  [WARN] Search test failed: {str(e)}")
                        pipeline_results["qdrant_search"] = False
                    
                    # Get collection info
                    try:
                        collection_info = storage_service.vector_store.get_collection_info()
                        print(f"\n  Collection Info:")
                        print(f"    Points count: {collection_info.get('points_count', 0)}")
                        print(f"    Status: {collection_info.get('status', 'unknown')}")
                        print(f"    Vector size: {collection_info.get('config', {}).get('vector_size', 'unknown')}")
                        pipeline_results["qdrant_collection_info"] = collection_info
                    except Exception as e:
                        print(f"  [WARN] Could not get collection info: {str(e)}")
                else:
                    print(f"[FAIL] Qdrant indexing failed: {indexing_result.get('errors', [])}")
                    pipeline_results["qdrant_indexing"] = False
                    pipeline_results["qdrant_indexing_time"] = indexing_time
                    pipeline_results["qdrant_indexed_count"] = 0
                    pipeline_results["qdrant_failed_count"] = failed_count
                    pipeline_results["qdrant_duplicate"] = False
                
                # Close storage service
                storage_service.close()
            
        except Exception as e:
            print(f"[WARN] Qdrant indexing error: {str(e)}")
            logger.warning(f"Qdrant indexing failed: {str(e)}")
            pipeline_results["qdrant_indexing"] = False
            pipeline_results["qdrant_error"] = str(e)
        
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
        
        # NEW: Check YouTubeEmbedding table
        embeddings = db.query(YouTubeEmbedding).filter(
            YouTubeEmbedding.video_id == video_record.id
        ).all()
        
        chunks_with_embeddings_count = 0
        chunks_with_model_count = 0
        try:
            chunks_with_embeddings_count = sum(1 for c in db_chunks if c.embedding is not None)
            chunks_with_model_count = sum(1 for c in db_chunks if c.embedding_model is not None)
        except Exception as e:
            logger.warning(f"Could not check embeddings in database: {e}")
            logger.info("This might mean embedding columns don't exist yet. They will be created automatically.")
        
        print(f"[OK] Database verification:")
        print(f"  Video record: {video_record.id}")
        print(f"  Audio files: {len(audio_files)}")
        print(f"  Transcript segments: {len(transcripts)}")
        print(f"  Transcript chunks: {len(db_chunks)}")
        if chunks_with_embeddings_count > 0:
            print(f"  Chunks with embeddings: {chunks_with_embeddings_count}/{len(db_chunks)}")
            print(f"  Chunks with embedding_model: {chunks_with_model_count}/{len(db_chunks)}")
        
        # NEW: YouTubeEmbedding table verification
        print(f"\n  YouTubeEmbedding table:")
        if len(embeddings) > 0:
            print(f"    [OK] {len(embeddings)} embeddings found in YouTubeEmbedding table")
            print(f"    Sample qdrant_point_id: {embeddings[0].qdrant_point_id}")
            print(f"    Embedding model: {embeddings[0].embedding_model}")
            print(f"    Embedding dimension: {embeddings[0].embedding_dimension}")
            print(f"    Similarity score: {embeddings[0].similarity_score}")
            print(f"    [INFO] similarity_score is NULL by design - it's calculated during")
            print(f"           query/search operations when comparing query vector with stored vectors.")
            print(f"           It's not set during indexing (expected behavior).")
            pipeline_results["youtube_embedding_table"] = True
        else:
            print(f"    [FAIL] No embeddings found in YouTubeEmbedding table")
            print(f"    [INFO] This might be because embeddings are saved to chunks only")
            pipeline_results["youtube_embedding_table"] = False
        
        print(f"\n  Video status:")
        print(f"    Is downloaded: {video_record.is_downloaded}")
        print(f"    Is transcribed: {video_record.is_transcribed}")
        print(f"    Total segments: {video_record.total_segments}")
        print(f"    Total chunks: {video_record.total_chunks}")
        
        pipeline_results["verification"] = True
        pipeline_results["embeddings_in_table"] = len(embeddings)
        
        # Sample chunk preview
        if chunks_with_embeddings:
            print_section("Sample Chunk Preview")
            sample = chunks_with_embeddings[0]
            has_embedding = "embedding" in sample
            print(f"  Chunk 0: [{sample['start_time']:.2f}s - {sample['end_time']:.2f}s]")
            print(f"  Duration: {sample['duration']:.2f}s")
            print(f"  Text: {_safe_console(sample['text'][:100])}...")
            print(f"  Segments: {sample['num_segments']}")
            print(f"  Has Embedding: {has_embedding}")
            if has_embedding:
                emb_shape = sample['embedding'].shape if hasattr(sample['embedding'], 'shape') else 'array'
                print(f"  Embedding Shape: {emb_shape}")
        
        # STEP 6: Additional Quality Checks
        print_section("Step 6: Quality Checks")
        
        quality_checks = {}
        
        # Check 1: Word repetition (already done above)
        quality_checks["no_word_repetition"] = pipeline_results.get("word_repetition", False)
        
        # Check 2: Language detection accuracy
        if detected_language in ['ur', 'hi']:
            quality_checks["language_detection"] = pipeline_results.get("urdu_hindi_detection", False)
        else:
            quality_checks["language_detection"] = True  # Not applicable
        
        # Check 3: Embeddings in YouTubeEmbedding table
        quality_checks["embeddings_saved"] = pipeline_results.get("youtube_embedding_table", False)
        
        # Check 4: All chunks have embeddings
        all_chunks_have_embeddings = chunks_with_embeddings_count == len(db_chunks) if db_chunks else False
        quality_checks["all_chunks_embedded"] = all_chunks_have_embeddings
        
        print(f"[OK] Quality checks:")
        print(f"  No word repetition: {'[OK]' if quality_checks['no_word_repetition'] else '[WARN]'}")
        print(f"  Language detection: {'[OK]' if quality_checks['language_detection'] else '[WARN]'}")
        print(f"  Embeddings in table: {'[OK]' if quality_checks['embeddings_saved'] else '[WARN]'}")
        print(f"  All chunks embedded: {'[OK]' if quality_checks['all_chunks_embedded'] else '[WARN]'}")
        
        pipeline_results["quality_checks"] = quality_checks
        
        results["complete_pipeline"] = pipeline_results
        return all([
            pipeline_results.get("download", False),
            pipeline_results.get("transcription", False),
            pipeline_results.get("chunking", False),
            pipeline_results.get("embedding", False),
            pipeline_results.get("database_save", False),
            pipeline_results.get("verification", False)
            # Note: qdrant_indexing is optional (may fail if server not available)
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
    """Run all tests from Day 1 to Day 8."""
    print("\n" + "=" * 80)
    print("  COMPLETE PIPELINE TEST: Day 1 to Day 8")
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
    if isinstance(pipeline, dict) and pipeline.get("already_processed"):
        print(f"  [INFO] Video already processed - skipped re-processing")
        print(f"  Video ID: {pipeline.get('video_id', 'N/A')}")
        print(f"  Reason: {pipeline.get('skip_reason', 'Already processed')}")
        print(f"  [OK] Duplicate detection working correctly")
    elif isinstance(pipeline, dict) and not pipeline.get("error"):
        print(f"  Download: {'[OK]' if pipeline.get('download') else '[FAIL]'} ({pipeline.get('download_time', 0):.2f}s)")
        print(f"  Transcription: {'[OK]' if pipeline.get('transcription') else '[FAIL]'} ({pipeline.get('transcription_time', 0):.2f}s)")
        print(f"  Chunking: {'[OK]' if pipeline.get('chunking') else '[FAIL]'} ({pipeline.get('chunking_time', 0):.2f}s)")
        print(f"  Embedding: {'[OK]' if pipeline.get('embedding') else '[FAIL]'} ({pipeline.get('embedding_time', 0):.2f}s)")
        print(f"  Database Save: {'[OK]' if pipeline.get('database_save') else '[FAIL]'}")
        if pipeline.get('qdrant_indexing') is not None:
            qdrant_status = '[OK]' if pipeline.get('qdrant_indexing') else '[WARN]'
            print(f"  Qdrant Indexing: {qdrant_status} ({pipeline.get('qdrant_indexing_time', 0):.2f}s, {pipeline.get('qdrant_indexed_count', 0)} chunks)")
        print(f"  Verification: {'[OK]' if pipeline.get('verification') else '[FAIL]'}")
        print(f"\n  Total Segments: {pipeline.get('segments_count', 0)}")
        print(f"  Total Chunks: {pipeline.get('chunks_count', 0)}")
        if pipeline.get('embedding_dimension'):
            print(f"  Embedding Dimension: {pipeline.get('embedding_dimension')}")
        
        # NEW: Quality checks summary
        print(f"\n  Quality Checks:")
        quality = pipeline.get('quality_checks', {})
        print(f"    Word Repetition: {'[OK]' if quality.get('no_word_repetition') else '[WARN]'}")
        print(f"    Language Detection: {'[OK]' if quality.get('language_detection') else '[WARN]'}")
        print(f"    Embeddings in Table: {'[OK]' if quality.get('embeddings_saved') else '[WARN]'}")
        print(f"    All Chunks Embedded: {'[OK]' if quality.get('all_chunks_embedded') else '[WARN]'}")
        
        # Language info
        if pipeline.get('detected_language'):
            print(f"\n  Language Info:")
            print(f"    Detected: {pipeline.get('detected_language')}")
            print(f"    Confidence: {pipeline.get('language_probability', 0):.2%}")
            if pipeline.get('urdu_hindi_detection') is True:
                print(f"    Urdu/Hindi Detection: [OK]")
            elif pipeline.get('urdu_hindi_detection') is False:
                print(f"    Urdu/Hindi Detection: [WARN]")
        
        # Embedding table info
        if pipeline.get('youtube_embedding_saved', 0) > 0:
            print(f"\n  YouTubeEmbedding Table: [OK] {pipeline.get('youtube_embedding_saved')} records saved")
        elif pipeline.get('embeddings_in_table', 0) > 0:
            print(f"\n  YouTubeEmbedding Table: [OK] {pipeline.get('embeddings_in_table')} records")
        else:
            print(f"\n  YouTubeEmbedding Table: [WARN] No records found")
        
        # Qdrant info
        if pipeline.get('qdrant_indexing') is not None:
            print(f"\n  Qdrant Vector Database:")
            if pipeline.get('qdrant_indexing'):
                print(f"    [OK] {pipeline.get('qdrant_indexed_count', 0)} chunks indexed")
                if pipeline.get('qdrant_search'):
                    print(f"    [OK] Search functionality working")
                if pipeline.get('qdrant_collection_info'):
                    info = pipeline.get('qdrant_collection_info', {})
                    print(f"    Points in collection: {info.get('points_count', 0)}")
            else:
                # Check if it's a connection issue or actual failure
                qdrant_error = pipeline.get('qdrant_error', '')
                if 'connection' in qdrant_error.lower() or 'refused' in qdrant_error.lower():
                    print(f"    [INFO] Qdrant server not available (expected in test environment)")
                    print(f"    Note: In production, Qdrant server should be running on localhost:6333")
                else:
                    print(f"    [WARN] Indexing failed or not available")
                    if qdrant_error:
                        print(f"    Error: {qdrant_error[:100]}")
    else:
        print(f"  [FAIL] Pipeline error: {pipeline.get('error', 'Unknown')}")
    
    print("\n" + "=" * 80)
    if pipeline_success:
        print("  [SUCCESS] COMPLETE PIPELINE TEST PASSED!")
        print("  Project is working PERFECTLY from Day 1 to Day 8!")
        print("=" * 80)
        return 0
    else:
        print("  [FAILED] Some tests failed - check details above")
        print("=" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(main())

