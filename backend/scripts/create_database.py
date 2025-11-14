import sys
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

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
            continue
    
    if not loaded:
        print(f"Warning: Could not load .env file. Using default environment variables.")

import os

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "dmrce_db")


def create_database():
    try:
        print("=" * 60)
        print("Creating Database")
        print("=" * 60)
        print(f"Host: {POSTGRES_HOST}:{POSTGRES_PORT}")
        print(f"User: {POSTGRES_USER}")
        print(f"Database: {POSTGRES_DB}")
        print("")
        
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD,
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = conn.cursor()
        
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{POSTGRES_DB}'")
        exists = cursor.fetchone()
        
        if exists:
            print(f"Database '{POSTGRES_DB}' already exists!")
        else:
            cursor.execute(f'CREATE DATABASE {POSTGRES_DB}')
            print(f"Database '{POSTGRES_DB}' created successfully!")
        
        cursor.close()
        conn.close()
        
        print("")
        print("=" * 60)
        print("Database creation completed!")
        print("=" * 60)
        
    except psycopg2.OperationalError as e:
        print(f"Database creation failed: {str(e)}")
        print("Please ensure:")
        print("  1. PostgreSQL is running")
        print("  2. Connection credentials are correct in .env file")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    create_database()

