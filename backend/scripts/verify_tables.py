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
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
        except Exception as e:
            continue

from app.db.postgres import engine, init_db
from app.core.config import get_settings
from app.core.utils import get_logger
import psycopg2

logger = get_logger()
settings = get_settings()

expected_tables = [
    'users',
    'youtube_videos',
    'youtube_transcripts',
    'youtube_embeddings',
    'youtube_audio_files'
]


def check_tables():
    try:
        print("=" * 60)
        print("Checking Database Tables")
        print("=" * 60)
        print(f"Database: {settings.POSTGRES_DB}")
        print(f"Host: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")
        print("")
        
        conn = psycopg2.connect(
            host=settings.POSTGRES_HOST,
            port=settings.POSTGRES_PORT,
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            database=settings.POSTGRES_DB
        )
        
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        existing_tables = [row[0] for row in cursor.fetchall()]
        
        print(f"Found {len(existing_tables)} tables in database:")
        for table in existing_tables:
            print(f"  - {table}")
        
        print("")
        print("Expected tables:")
        for table in expected_tables:
            if table in existing_tables:
                print(f"  {table}")
            else:
                print(f"  {table} - MISSING")
        
        missing_tables = [t for t in expected_tables if t not in existing_tables]
        
        cursor.close()
        conn.close()
        
        if missing_tables:
            print("")
            print("=" * 60)
            print(" Some tables are missing!")
            print("=" * 60)
            print("Run this command to create all tables:")
            print("  python scripts/init_database.py")
            return False
        else:
            print("")
            print("=" * 60)
            print("All tables exist!")
            print("=" * 60)
            return True
            
    except psycopg2.OperationalError as e:
        print(f"Connection failed: {str(e)}")
        print("Please ensure:")
        print("  1. PostgreSQL is running")
        print("  2. Database exists (run: python scripts/create_database.py)")
        print("  3. Connection credentials are correct")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False


if __name__ == "__main__":
    success = check_tables()
    if not success:
        print("")
        response = input("Do you want to create missing tables now? (y/n): ")
        if response.lower() == 'y':
            print("")
            print("Creating tables...")
            try:
                init_db()
                print("Tables created successfully!")
                print("")
                check_tables()
            except Exception as e:
                print(f"Failed to create tables: {str(e)}")
    sys.exit(0 if success else 1)

