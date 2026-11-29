import sys
from pathlib import Path
from dotenv import load_dotenv

# Add backend directory to sys.path to allow imports
backend_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(backend_dir))

# Load environment variables before importing app configurations
env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)
    print(f"Loaded environment from {env_path}")

from app.db.postgres import engine, Base
from app.db.models import EvaluationLog  # ensures it is registered in metadata

def run_migration():
    print("Running migration: Creating evaluation_logs table...")
    
    # 1. Create new tables
    Base.metadata.create_all(bind=engine)
    print("New tables created (if they did not exist).")
        
    print("Migration completed successfully!")

if __name__ == "__main__":
    run_migration()
