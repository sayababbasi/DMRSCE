import sys
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

env_path = backend_dir.parent / "env" / "local.env"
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
        except (UnicodeDecodeError, UnicodeError):
            continue
        except Exception as e:
            print(f"Warning: Error loading .env with {encoding}: {e}")
            continue
    
    if not loaded:
        print(f"Warning: Could not load .env file with any encoding. Using default environment variables.")
        print("Please check your PostgreSQL password in env/local.env file.")
else:
    print(f"Warning: {env_path} not found. Using default environment variables.")

from app.db.postgres import init_db, engine
from app.db import models
from app.core.config import get_settings
from app.core.utils import get_logger

logger = get_logger()
settings = get_settings()


def main():
    try:
        logger.info("=" * 60)
        logger.info("Database Initialization")
        logger.info("=" * 60)
        logger.info(f"Database: {settings.POSTGRES_DB}")
        logger.info(f"Host: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")
        logger.info(f"User: {settings.POSTGRES_USER}")
        logger.info(f"Password: {'*' * len(settings.POSTGRES_PASSWORD) if settings.POSTGRES_PASSWORD else 'NOT SET'}")
        logger.info("")
        
        logger.info("Testing database connection...")
        with engine.connect() as conn:
            logger.info("Database connection successful!")
        
        logger.info("")
        logger.info("Creating database tables...")
        init_db()
        
        logger.info("")
        logger.info("=" * 60)
        logger.info("Database initialization completed successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Database initialization failed: {error_msg}")
        
        if "does not exist" in error_msg.lower():
            logger.error("")
            logger.error("Database does not exist!")
            logger.error("Please run this command first to create the database:")
            logger.error("   python scripts/create_database.py")
            logger.error("")
            logger.error("Or create it manually in pgAdmin:")
            logger.error("  1. Open pgAdmin")
            logger.error("  2. Right-click on 'Databases' → Create → Database")
            logger.error(f"  3. Name: {settings.POSTGRES_DB}")
            logger.error("  4. Owner: postgres")
            logger.error("  5. Click Save")
        else:
            logger.error("Please ensure:")
            logger.error("  1. PostgreSQL is running")
            logger.error("  2. Database exists (or create it manually)")
            logger.error("  3. Connection credentials are correct in .env file")
        sys.exit(1)


if __name__ == "__main__":
    main()

