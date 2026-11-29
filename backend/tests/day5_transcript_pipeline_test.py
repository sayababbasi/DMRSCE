"""Day 5: Transcript pipeline regression test suite."""

import sys
import time
import json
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
        except Exception:
            continue

from app.ml.youtube.yt_pipeline import process_video
from app.ml.speech.whisper_infer import transcribe, _verify_timestamp_alignment
from app.ml.youtube.transcript_chunker import chunk_transcript
from app.db.postgres import get_db
from app.db.models import (
    User,
    YouTubeVideo,
    YouTubeAudioFile,
    YouTubeTranscript,
    YouTubeTranscriptChunk,
)
from app.core.utils import get_logger

logger = get_logger()

TEST_VIDEOS = {
    "short": "https://youtube.com/shorts/xCIshTdheOY?si=Z5FUxhqSJXe6hDtp",
    "medium": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
}

performance: List[Dict[str, Any]] = []


def _safe_console(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    try:
        text.encode(encoding)
        return text
    except UnicodeEncodeError:
        return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def track(operation: str, started_at: float, meta: Optional[Dict[str, Any]] = None) -> None:
    duration = round(time.time() - started_at, 2)
    entry = {"op": operation, "seconds": duration, "meta": meta or {}}
    performance.append(entry)
    print(f"  {operation}: {duration:.2f}s")


def ensure_user(db) -> None:
    user = db.query(User).filter(User.id == 1).first()
    if user:
        return
    import hashlib

    db.add(
        User(
            id=1,
            username="test_user",
            email="test@example.com",
            hashed_password=hashlib.sha256("test_password".encode()).hexdigest(),
            is_active=True,
        )
    )
    db.commit()


def persist_chunks(db, video_id: int, chunks: List[Dict[str, Any]], strategy: str) -> None:
    db.query(YouTubeTranscriptChunk).filter(YouTubeTranscriptChunk.video_id == video_id).delete()
    for chunk in chunks:
        db.add(
            YouTubeTranscriptChunk(
                video_id=video_id,
                chunk_uid=chunk["chunk_id"],
                chunk_index=chunk["chunk_index"],
                strategy=strategy,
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
    video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
    if video:
        video.total_chunks = len(chunks)
        video.chunk_strategy = strategy
    db.commit()


def validate_chunks(chunks: List[Dict[str, Any]]) -> None:
    if not chunks:
        raise AssertionError("No transcript chunks generated")
    for chunk in chunks:
        if chunk["duration"] > 60.0:
            raise AssertionError(f"Chunk exceeds one-minute cap: {chunk['duration']}s")


def pipeline(label: str, url: str, folder: str) -> bool:
    print("\n" + "=" * 60)
    print(f"Pipeline: {label}")
    print("=" * 60)

    db = next(get_db())
    ensure_user(db)

    output_dir = BASE_DIR.parent / "data" / "youtube" / folder
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        start = time.time()
        result = process_video(url=url, output_dir=output_dir, db=db, user_id=1)
        track(f"{label} download", start, {"duration": result.get("video_info", {}).get("length")})

        video = result.get("video_record")
        if not video:
            raise RuntimeError("Missing video record")

        wav_path = Path(result.get("wav_audio"))
        video_meta = {
            "title": video.title,
            "duration_seconds": video.duration_seconds,
            "channel_name": video.channel_name,
            "video_id": video.video_id,
        }

        start = time.time()
        transcript = transcribe(audio_path=wav_path, db=db, video_id=video.id, video_metadata=video_meta)
        track(
            f"{label} transcription",
            start,
            {"segments": len(transcript.get("segments", [])), "language": transcript.get("language")},
        )

        segments = transcript.get("segments", [])
        if not segments:
            raise RuntimeError("No segments returned by Whisper")

        alignment = transcript.get("metadata", {}).get("timestamp_alignment", {})
        if not alignment.get("is_valid"):
            print(f"[WARN] Alignment issues detected: {alignment.get('issues')}")

        start = time.time()
        chunks = chunk_transcript(segments=segments, video_id=video.id, strategy="hybrid")
        track(f"{label} chunking", start, {"chunks": len(chunks)})
        validate_chunks(chunks)
        persist_chunks(db, video.id, chunks, "hybrid")

        db.refresh(video)
        print(f"Video ID: {video.id}")
        print(f"Segments stored: {video.total_segments}")
        print(f"Chunks stored: {video.total_chunks}")
        print(f"Chunk sample: {_safe_console(chunks[0]['text'][:80])}...")
        return True
    except Exception as exc:
        logger.exception("Pipeline failure")
        print(f"[FAIL] {label}: {_safe_console(str(exc))}")
        return False
    finally:
        db.close()


def error_suite() -> bool:
    print("\n" + "=" * 60)
    print("Error handling")
    print("=" * 60)

    cases = {
        "invalid_url": {
            "url": "https://invalid-url",
            "expect": ValueError,
        },
        "missing_video": {
            "url": "https://www.youtube.com/watch?v=00000000000",
            "expect": RuntimeError,
        },
    }

    ok = True
    for name, payload in cases.items():
        try:
            process_video(url=payload["url"], output_dir=Path("/tmp/test"))
            print(f"[FAIL] {name} did not raise")
            ok = False
        except payload["expect"]:
            print(f"[OK] {name}")
        except Exception as exc:
            print(f"[WARN] {name} raised unexpected error: {exc}")
            ok = False
    return ok


def chunking_smoke() -> bool:
    segments = [
        {"id": 0, "start": 0.0, "end": 12.0, "text": "Intro section ending."},
        {"id": 1, "start": 12.0, "end": 35.0, "text": "Body text keeps going", "boundary": {"is_natural_break": False}},
        {"id": 2, "start": 35.0, "end": 58.0, "text": "Closing thoughts."},
    ]
    chunks = chunk_transcript(segments=segments, video_id=None, strategy="hybrid")
    validate_chunks(chunks)
    print(f"Chunk smoke test produced {len(chunks)} chunk(s)")
    return True


def timestamp_checks() -> bool:
    valid = [
        {"start": 0.0, "end": 5.0, "text": "One"},
        {"start": 5.0, "end": 10.0, "text": "Two"},
    ]
    invalid = [
        {"start": 0.0, "end": 5.0, "text": "One"},
        {"start": 4.5, "end": 8.0, "text": "Overlap"},
    ]
    good = _verify_timestamp_alignment(valid, 10.0)
    bad = _verify_timestamp_alignment(invalid, 10.0)
    print(f"Alignment pass: {good['is_valid']}, coverage {good['coverage']}%")
    print(f"Alignment fail detected: {not bad['is_valid']}")
    return good["is_valid"] and (not bad["is_valid"])


def perf_summary() -> None:
    if not performance:
        return
    print("\n" + "=" * 60)
    print("Performance summary")
    print("=" * 60)
    for entry in performance:
        print(f"{entry['op']}: {entry['seconds']}s -> {entry['meta']}")


def main() -> int:
    print("\n" + "=" * 60)
    print("Day 5: Transcript Pipeline Tests")
    print("=" * 60)

    results = {}
    db = next(get_db())
    try:
        db.execute(text("SELECT 1"))
        results["db"] = True
    except Exception as exc:
        print(f"[FAIL] database check: {exc}")
        results["db"] = False
    finally:
        db.close()

    if results["db"]:
        results["short_video"] = pipeline("short", TEST_VIDEOS["short"], "test_short")
        results["medium_video"] = pipeline("medium", TEST_VIDEOS["medium"], "test_medium")

    results["chunking_smoke"] = chunking_smoke()
    results["timestamp"] = timestamp_checks()
    results["errors"] = error_suite()

    perf_summary()

    print("\n" + "=" * 60)
    print("Results")
    print("=" * 60)
    for name, status in results.items():
        print(f"{'[PASS]' if status else '[FAIL]'} {name}")

    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

