import sys
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).resolve().parent
sys.path.append(str(backend_dir))

env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)

from app.db.postgres import engine, Base
from app.db.models import CodeProject, CodeFile, CodeReview, GeneratedCode

def run_migration():
    print("Running migration for ACIEA module...")
    Base.metadata.create_all(bind=engine)
    print("ACIEA tables created successfully!")

if __name__ == "__main__":
    run_migration()
