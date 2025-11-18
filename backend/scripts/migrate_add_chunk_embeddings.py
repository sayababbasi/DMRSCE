import sys
from pathlib import Path
from sqlalchemy import text
from dotenv import load_dotenv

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

sys.path.insert(0, str(BASE_DIR))

from app.core.utils import get_logger
from app.core.config import get_settings
from sqlalchemy import create_engine, text as sql_text
from sqlalchemy.orm import sessionmaker

logger = get_logger()
settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=False
)

def run_migration():
    logger.info("=" * 60)
    logger.info("Running migration: add embedding columns to youtube_transcript_chunks")
    logger.info("=" * 60)

    try:
        logger.info(f"Connecting to database: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
        
        with engine.begin() as connection:
            logger.info("Step 1/4: Checking if table exists...")
            result = connection.execute(sql_text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'youtube_transcript_chunks'
                );
            """))
            table_exists = result.scalar()
            
            if not table_exists:
                logger.error("Table 'youtube_transcript_chunks' does not exist. Please run init_database.py first.")
                sys.exit(1)
            
            logger.info("Step 2/4: Checking if 'embedding' column exists...")
            result = connection.execute(sql_text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'youtube_transcript_chunks' 
                    AND column_name = 'embedding'
                );
            """))
            embedding_exists = result.scalar()
            
            if not embedding_exists:
                logger.info("Adding 'embedding' column to youtube_transcript_chunks table...")
                connection.execute(sql_text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding BYTEA"))
                logger.info("'embedding' column added.")
            else:
                logger.info("'embedding' column already exists. Skipping.")

            logger.info("Step 3/4: Checking if 'embedding_model' column exists...")
            result = connection.execute(sql_text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'youtube_transcript_chunks' 
                    AND column_name = 'embedding_model'
                );
            """))
            model_exists = result.scalar()
            
            if not model_exists:
                logger.info("Adding 'embedding_model' column to youtube_transcript_chunks table...")
                connection.execute(sql_text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding_model VARCHAR(200)"))
                logger.info("'embedding_model' column added.")
            else:
                logger.info("'embedding_model' column already exists. Skipping.")

            logger.info("Step 4/4: Checking if 'embedding_dimension' column exists...")
            result = connection.execute(sql_text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'youtube_transcript_chunks' 
                    AND column_name = 'embedding_dimension'
                );
            """))
            dimension_exists = result.scalar()
            
            if not dimension_exists:
                logger.info("Adding 'embedding_dimension' column to youtube_transcript_chunks table...")
                connection.execute(sql_text("ALTER TABLE youtube_transcript_chunks ADD COLUMN embedding_dimension INTEGER"))
                logger.info("'embedding_dimension' column added.")
            else:
                logger.info("'embedding_dimension' column already exists. Skipping.")
            
            logger.info("Migration completed successfully.")

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    run_migration()

