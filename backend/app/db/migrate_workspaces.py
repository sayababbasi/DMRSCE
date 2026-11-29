import sys
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import text

# Add backend directory to sys.path to allow imports
backend_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(backend_dir))

# Load environment variables before importing app configurations
env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)
    print(f"Loaded environment from {env_path}")

from app.db.postgres import engine, Base
from app.db.models import Workspace, ChatSession, ChatMessage  # ensures they are registered in metadata

def run_migration():
    print("Running migration: Creating workspaces, chat_sessions, and chat_messages tables...")
    
    # 1. Create new tables
    Base.metadata.create_all(bind=engine)
    print("New tables created (if they did not exist).")
    
    # 2. Add workspace_id columns to existing tables
    with engine.begin() as conn:
        print("Altering existing tables to add workspace_id foreign keys...")
        
        # Add workspace_id to pdf_documents
        conn.execute(text("""
            ALTER TABLE pdf_documents 
            ADD COLUMN IF NOT EXISTS workspace_id INTEGER REFERENCES workspaces(id) ON DELETE SET NULL;
        """))
        print("Column workspace_id added to pdf_documents (or already exists).")
        
        # Add workspace_id to youtube_videos
        conn.execute(text("""
            ALTER TABLE youtube_videos 
            ADD COLUMN IF NOT EXISTS workspace_id INTEGER REFERENCES workspaces(id) ON DELETE SET NULL;
        """))
        print("Column workspace_id added to youtube_videos (or already exists).")
        
    print("Migration completed successfully!")

if __name__ == "__main__":
    from dotenv import load_dotenv
    env_path = backend_dir.parent / "env" / "local.env"
    if env_path.exists():
        load_dotenv(env_path, override=True)
        print(f"Loaded environment from {env_path}")
    run_migration()
