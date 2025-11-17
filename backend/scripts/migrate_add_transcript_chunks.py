import sys
from pathlib import Path
from textwrap import dedent

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND_DIR))

ENV_PATH = BACKEND_DIR.parent / "env" / "local.env"
if ENV_PATH.exists():
    encodings = ["utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "latin-1"]
    for encoding in encodings:
        try:
            with open(ENV_PATH, "r", encoding=encoding) as env_file:
                load_dotenv(stream=env_file, override=True)
            break
        except (UnicodeError, OSError):
            continue

from app.db.postgres import engine
from app.core.utils import get_logger

logger = get_logger()


STEPS = [
    text(
        """
        ALTER TABLE youtube_videos
        ADD COLUMN IF NOT EXISTS total_chunks INTEGER DEFAULT 0;
        """
    ),
    text(
        """
        ALTER TABLE youtube_videos
        ADD COLUMN IF NOT EXISTS chunk_strategy VARCHAR(50);
        """
    ),
    text(
        dedent(
            """
            CREATE TABLE IF NOT EXISTS youtube_transcript_chunks (
                id SERIAL PRIMARY KEY,
                video_id INTEGER NOT NULL REFERENCES youtube_videos(id) ON DELETE CASCADE,
                chunk_uid VARCHAR(64) UNIQUE NOT NULL,
                chunk_index INTEGER NOT NULL,
                strategy VARCHAR(50) NOT NULL,
                chunk_priority INTEGER,
                text TEXT NOT NULL,
                text_length INTEGER NOT NULL,
                start_time DOUBLE PRECISION NOT NULL,
                end_time DOUBLE PRECISION NOT NULL,
                duration DOUBLE PRECISION NOT NULL,
                num_segments INTEGER NOT NULL,
                avg_confidence DOUBLE PRECISION,
                segment_indices TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
            """
        )
    ),
    text(
        """
        CREATE INDEX IF NOT EXISTS idx_youtube_transcript_chunks_video_id
        ON youtube_transcript_chunks(video_id);
        """
    ),
    text(
        """
        UPDATE youtube_videos
        SET total_chunks = COALESCE(total_chunks, 0)
        WHERE total_chunks IS NULL;
        """
    ),
]


def main() -> int:
    logger.info("=" * 60)
    logger.info("Running migration: add transcript chunk storage")
    logger.info("=" * 60)

    try:
        with engine.begin() as conn:
            for idx, stmt in enumerate(STEPS, start=1):
                logger.info("Step %s/5", idx)
                conn.execute(stmt)
        logger.info("Migration completed successfully.")
        return 0
    except SQLAlchemyError as exc:
        logger.exception("Migration failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

