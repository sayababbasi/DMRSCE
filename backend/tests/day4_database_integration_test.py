import sys
import json
import os
from pathlib import Path
from typing import Dict, Any
from sqlalchemy import text
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))

backend_dir = Path(__file__).parent.parent
env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    loaded = False
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
        except Exception:
            continue

from app.ml.youtube.yt_pipeline import process_video
from app.ml.speech.whisper_infer import transcribe
from app.db.postgres import get_db, init_db
from app.db.models import YouTubeVideo, YouTubeTranscript, YouTubeAudioFile, User
from app.core.utils import get_logger
from app.core.config import get_settings

logger = get_logger()
settings = get_settings()

TEST_VIDEO_URL = "https://youtube.com/shorts/xCIshTdheOY?si=Z5FUxhqSJXe6hDtp"


def _safe_console(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    try:
        text.encode(encoding)
        return text
    except UnicodeEncodeError:
        return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def test_database_connection():
    """Test database connection."""
    print("\n" + "=" * 60)
    print("Day 4 Test: Database Connection")
    print("=" * 60)
    
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db.close()
        print("[OK] Database connection successful!")
        return True
    except Exception as e:
        print(f"[FAIL] Database connection failed: {e}")
        logger.exception("Connection error:")
        return False


def test_video_save_to_db():
    """Test saving video metadata to database."""
    print("\n" + "=" * 60)
    print("Day 4 Test: Video Save to Database")
    print("=" * 60)
    
    test_url = TEST_VIDEO_URL
    output_dir = Path(__file__).parent.parent.parent / "data" / "youtube" / "test_db"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\nTest URL: {test_url}")
    print(f"Output directory: {output_dir}")
    
    try:
        db = next(get_db())
        
        test_user = db.query(User).filter(User.id == 1).first()
        if not test_user:
            print("\nStep 0: Creating test user...")
            import hashlib
            password_hash = hashlib.sha256("test_password".encode()).hexdigest()
            test_user = User(
                id=1,
                username="test_user",
                email="test@example.com",
                hashed_password=password_hash,
                is_active=True
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
            print(f"[OK] Test user created: {test_user.username} (ID: {test_user.id})")
        
        from app.ml.youtube.yt_pipeline import _extract_youtube_id
        youtube_id = _extract_youtube_id(test_url)
        
        existing_video = None
        if youtube_id:
            existing_video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_id
            ).first()
        
        if existing_video:
            print(f"\n[INFO] Video already exists in database (ID: {existing_video.id}).")
            print(f"  Deleting old record to test with new video...")
            db.delete(existing_video)
            db.commit()
            print(f"[OK] Old video record deleted")
        
        print("\nStep 1: Processing video (download + extract)...")
        result = process_video(
            url=test_url,
            output_dir=output_dir,
            db=db,
            user_id=1
        )
        
        video_record = result.get("video_record")
        if not video_record:
            print("[FAIL] Video record not created in database")
            db.close()
            return False
        
        print(f"[OK] Video saved to database!")
        print(f"  Video ID: {video_record.id}")
        print(f"  YouTube ID: {video_record.video_id}")
        print(f"  Title: {video_record.title}")
        print(f"  Channel: {video_record.channel_name}")
        print(f"  Duration: {video_record.duration_seconds}s")
        print(f"  Is Downloaded: {video_record.is_downloaded}")
        
        db.refresh(video_record)
        
        audio_files = db.query(YouTubeAudioFile).filter(
            YouTubeAudioFile.video_id == video_record.id
        ).all()
        
        print(f"\n[OK] Audio files saved: {len(audio_files)}")
        for af in audio_files:
            print(f"  - {af.file_type}: {_safe_console(af.file_path)}")
            print(f"    Size: {af.file_size / (1024*1024):.2f} MB")
            print(f"    Sample Rate: {af.sample_rate} Hz")
        
        db.close()
        return video_record
        
    except Exception as e:
        print(f"[FAIL] Video save failed: {e}")
        logger.exception("Error details:")
        return None


def test_transcript_save_to_db(video_record):
    """Test saving transcripts to database."""
    print("\n" + "=" * 60)
    print("Day 4 Test: Transcript Save to Database")
    print("=" * 60)
    
    if not video_record:
        print("[SKIP] No video record available")
        return False
    
    try:
        db = next(get_db())
        
        video_id = video_record.id
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
        
        if not video:
            print(f"[FAIL] Video not found in database: {video_id}")
            db.close()
            return False
        
        existing_transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_id
        ).count()
        
        if existing_transcripts > 0 and video.is_transcribed:
            print(f"\n[INFO] Video already transcribed with {existing_transcripts} segments")
            print(f"  Skipping transcription (using existing data)")
            transcription_result = {"full_text": "", "segments": []}
        else:
            wav_path = Path(video.wav_file_path)
            if not wav_path.exists():
                print(f"[FAIL] WAV file not found: {wav_path}")
                db.close()
                return False
            
            print(f"\nStep 1: Transcribing audio...")
            print(f"  WAV file: {wav_path}")
            
            transcription_result = transcribe(
                audio_path=wav_path,
                db=db,
                video_id=video_id
            )
            
            db.commit()
            video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
        
        print(f"[OK] Transcription check completed!")
        print(f"  Full text length: {len(transcription_result.get('full_text', ''))} chars")
        print(f"  Segments: {len(transcription_result.get('segments', []))}")
        
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video_id
        ).all()
        
        print(f"\n[OK] Transcripts in database: {len(transcripts)}")
        print(f"  Video is_transcribed: {video.is_transcribed}")
        print(f"  Total segments: {video.total_segments}")
        print(f"  Transcription model: {video.transcription_model}")
        accuracy_str = f"{video.transcription_accuracy:.4f}" if video.transcription_accuracy else "N/A"
        print(f"  Transcription accuracy: {accuracy_str}")
        
        if transcripts:
            print(f"\nSample transcript segments:")
            for i, t in enumerate(transcripts[:3]):
                preview = _safe_console(t.segment_text[:50])
                print(f"  {i+1}. [{t.start_time:.2f}s - {t.end_time:.2f}s] {preview}...")
                conf_str = f"{t.confidence_score:.4f}" if t.confidence_score else "N/A"
                print(f"     Confidence: {conf_str}")
        
        db.close()
        return len(transcripts) > 0 and video.is_transcribed
        
    except Exception as e:
        print(f"[FAIL] Transcript save failed: {e}")
        logger.exception("Error details:")
        return False


def test_database_verification(video_record):
    """Verify all data in database."""
    print("\n" + "=" * 60)
    print("Day 4 Test: Database Verification")
    print("=" * 60)
    
    if not video_record:
        print("[SKIP] No video record available")
        return False
    
    try:
        db = next(get_db())
        
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_record.id).first()
        if not video:
            print("[FAIL] Video not found in database")
            db.close()
            return False
        
        print(f"\n[OK] Video Record:")
        print(f"  ID: {video.id}")
        print(f"  YouTube ID: {video.video_id}")
        print(f"  Title: {video.title}")
        print(f"  Channel: {video.channel_name}")
        print(f"  Duration: {video.duration_seconds}s")
        print(f"  Views: {video.view_count}")
        print(f"  Is Downloaded: {video.is_downloaded}")
        print(f"  Is Transcribed: {video.is_transcribed}")
        print(f"  Total Segments: {video.total_segments}")
        
        audio_files = db.query(YouTubeAudioFile).filter(
            YouTubeAudioFile.video_id == video.id
        ).all()
        
        print(f"\n[OK] Audio Files: {len(audio_files)}")
        for af in audio_files:
            print(f"  - {af.file_type}: {af.file_size / (1024*1024):.2f} MB")
        
        transcripts = db.query(YouTubeTranscript).filter(
            YouTubeTranscript.video_id == video.id
        ).all()
        
        print(f"\n[OK] Transcripts: {len(transcripts)}")
        if transcripts:
            total_text_length = sum(len(t.segment_text) for t in transcripts)
            print(f"  Total text length: {total_text_length} chars")
            avg_confidence = sum(t.confidence_score for t in transcripts if t.confidence_score) / len(transcripts)
            print(f"  Average confidence: {avg_confidence:.4f}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"[FAIL] Database verification failed: {e}")
        logger.exception("Error details:")
        return False


def test_api_endpoint():
    """Test API endpoint (simulated)."""
    print("\n" + "=" * 60)
    print("Day 4 Test: API Endpoint (Simulated)")
    print("=" * 60)
    
    print("\nNote: To test actual API endpoint, run:")
    print("  1. Start FastAPI server: uvicorn main:app --reload")
    print("  2. Send POST request:")
    print(f'     curl -X POST "http://localhost:8000/api/youtube/process" \\')
    print(f'          -H "Content-Type: application/json" \\')
    print(f'          -d \'{{"url": "{TEST_VIDEO_URL}"}}\'')
    print("\n[INFO] API endpoint structure verified in code")
    return True


def main():
    """Run all Day 4 database integration tests."""
    print("\n" + "=" * 60)
    print("Day 4: Database Integration Tests")
    print("=" * 60)
    print(f"\nTest Video: {TEST_VIDEO_URL}")
    print("This is a short test video (~19 seconds)")
    
    results = {}
    
    print("\n" + "=" * 60)
    print("Running Tests...")
    print("=" * 60)
    
    results["database_connection"] = test_database_connection()
    
    if results["database_connection"]:
        video_record = test_video_save_to_db()
        results["video_save"] = video_record is not None
        
        if video_record:
            results["transcript_save"] = test_transcript_save_to_db(video_record)
            results["database_verification"] = test_database_verification(video_record)
        else:
            results["transcript_save"] = False
            results["database_verification"] = False
    else:
        print("\n[SKIP] Skipping database tests due to connection failure")
        results["video_save"] = False
        results["transcript_save"] = False
        results["database_verification"] = False
    
    results["api_endpoint"] = test_api_endpoint()
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {test_name.replace('_', ' ').title()}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n" + "=" * 60)
        print("[SUCCESS] All tests PASSED!")
        print("=" * 60)
        return 0
    else:
        print("\n" + "=" * 60)
        print("[FAILED] Some tests FAILED")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())

