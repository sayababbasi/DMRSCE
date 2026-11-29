import sys
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import text

env_path = Path(__file__).parent.parent.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    loaded = False
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            print(f"Loaded environment variables from: {env_path} (encoding: {encoding})")
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError, OSError):
            continue
    if not loaded:
        print(f"Warning: Could not load {env_path} with any encoding. Using default environment variables.")
else:
    print(f"Warning: {env_path} not found. Using default environment variables.")

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.postgres import engine  # noqa: E402
from app.core.utils import get_logger  # noqa: E402
from app.core.config import get_settings  # noqa: E402

settings = get_settings()
logger = get_logger(__name__)


def run_sql(statement: str):
    """Execute a SQL statement with logging."""
    with engine.connect() as conn:
        logger.info(statement.strip())
        conn.execute(text(statement))
        conn.commit()


def migrate():
    """Update youtube video and summary constraints for per-user isolation."""
    try:
        logger.info(
            "Updating youtube video constraints using DB %s@%s:%s/%s",
            settings.POSTGRES_USER,
            settings.POSTGRES_HOST,
            settings.POSTGRES_PORT,
            settings.POSTGRES_DB,
        )

        # Drop old unique constraint on youtube_videos.video_id if it exists
        run_sql("ALTER TABLE youtube_videos DROP CONSTRAINT IF EXISTS youtube_videos_video_id_key;")
        run_sql("ALTER TABLE youtube_videos DROP CONSTRAINT IF EXISTS uq_user_video_id;")
        
        # Drop unique index on video_id alone if it exists (this is the main issue)
        run_sql("DROP INDEX IF EXISTS ix_youtube_videos_video_id;")

        # Add new composite unique constraint (user_id, video_id)
        run_sql(
            "ALTER TABLE youtube_videos "
            "ADD CONSTRAINT uq_user_video_id UNIQUE (user_id, video_id);"
        )
        
        # Recreate non-unique index on video_id for performance (NOT unique)
        run_sql(
            "CREATE INDEX IF NOT EXISTS ix_youtube_videos_video_id "
            "ON youtube_videos(video_id);"
        )

        # Ensure summary table has uniqueness per user/video/type/sections
        run_sql("ALTER TABLE youtube_summary_history DROP CONSTRAINT IF EXISTS uq_user_video_summary_type;")
        run_sql(
            "ALTER TABLE youtube_summary_history "
            "ADD CONSTRAINT uq_user_video_summary_type "
            "UNIQUE (user_id, video_id, summary_type, use_sections);"
        )

        logger.info("✓ Constraint migration completed successfully.")
        return True
    except Exception as exc:
        logger.error("Migration failed: %s", exc)
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)

