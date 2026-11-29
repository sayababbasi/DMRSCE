
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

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

from app.db.postgres import engine, Base
from app.db.models import YouTubeQAHistory, YouTubeSummaryHistory
from app.core.utils import get_logger
from app.core.config import get_settings

settings = get_settings()
logger = get_logger(__name__)

# Verify database connection settings
logger.info(f"Database connection: {settings.POSTGRES_USER}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")


def migrate():
    """Create QA and Summary history tables"""
    try:
        logger.info("Creating QA and Summary history tables...")
        
        # Create tables
        YouTubeQAHistory.__table__.create(bind=engine, checkfirst=True)
        YouTubeSummaryHistory.__table__.create(bind=engine, checkfirst=True)
        
        logger.info("✓ Tables created successfully!")
        logger.info("  - youtube_qa_history")
        logger.info("  - youtube_summary_history")
        
        return True
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)

