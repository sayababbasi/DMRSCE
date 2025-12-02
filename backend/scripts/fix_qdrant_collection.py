"""
Script to fix Qdrant collection corruption by recreating it.
Can be called programmatically or run as a standalone script.

Usage:
    python -m backend.scripts.fix_qdrant_collection
    
    OR from code:
    from backend.scripts.fix_qdrant_collection import fix_qdrant_collection_script
    result = fix_qdrant_collection_script()
"""

import sys
import time
from pathlib import Path
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

# Setup paths and environment
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv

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

from app.db.qdrant_client import QdrantVectorStore
from app.db.postgres import SessionLocal
from app.db.models import YouTubeVideo
from app.core.config import get_settings
from app.core.utils import get_logger

logger = get_logger(__name__)
settings = get_settings()


def fix_qdrant_collection_script(
    db: Optional[Session] = None,
    mark_videos_not_indexed: bool = True,
    force_recreate: bool = False
) -> Dict[str, Any]:
    """
    Fix Qdrant collection corruption by recreating it.
    
    Args:
        db: Optional database session. If None, creates a new one.
        mark_videos_not_indexed: If True, marks all videos as not indexed in database.
        force_recreate: If True, recreates collection even if healthy.
    
    Returns:
        Dictionary with status, message, and details.
    """
    db_session = db
    should_close_db = False
    
    try:
        # Create DB session if not provided
        if db_session is None:
            db_session = SessionLocal()
            should_close_db = True
        
        logger.info("=" * 60)
        logger.info("Qdrant Collection Fix Script")
        logger.info("=" * 60)
        
        # Initialize Qdrant vector store
        vector_store = QdrantVectorStore(use_memory=settings.QDRANT_USE_MEMORY)
        
        logger.info(f"Collection name: {vector_store.collection_name}")
        logger.info(f"Qdrant mode: {'memory' if settings.QDRANT_USE_MEMORY else 'server'}")
        
        # Check health first (unless force recreate)
        if not force_recreate:
            logger.info("Checking collection health...")
            health_status = vector_store.check_collection_health()
            
            corruption_detected = health_status.get("corruption_detected", False)
            is_healthy = health_status.get("healthy", False)
            
            logger.info(f"Health status: {'healthy' if is_healthy else 'unhealthy'}")
            logger.info(f"Corruption detected: {corruption_detected}")
            
            if is_healthy and not corruption_detected:
                logger.info("✅ Collection is healthy, no fix needed")
                return {
                    "status": "success",
                    "message": "Collection is healthy, no fix needed",
                    "healthy": True,
                    "corruption_detected": False,
                    "details": health_status
                }
        else:
            logger.warning("Force recreate enabled - skipping health check")
        
        # Fix corruption by recreating collection
        logger.warning("⚠️  Starting collection fix/recreation...")
        logger.warning("⚠️  WARNING: This will DELETE all indexed data!")
        
        fixed = vector_store._fix_collection_corruption()
        
        if not fixed:
            error_msg = "Failed to fix collection corruption"
            logger.error(f"❌ {error_msg}")
            return {
                "status": "error",
                "message": error_msg,
                "corruption_fixed": False
            }
        
        logger.info("✅ Collection recreated successfully")
        
        # Mark all videos as not indexed
        if mark_videos_not_indexed:
            try:
                logger.info("Marking all videos as not indexed...")
                updated_count = db_session.query(YouTubeVideo).update({"is_indexed": False})
                db_session.commit()
                logger.info(f"✅ Marked {updated_count} videos as not indexed")
            except Exception as db_error:
                logger.error(f"⚠️  Warning: Failed to update video indexes: {str(db_error)}")
                if should_close_db:
                    db_session.rollback()
        
        logger.info("=" * 60)
        logger.info("✅ Collection fix completed successfully!")
        logger.info("=" * 60)
        
        return {
            "status": "success",
            "message": "Collection recreated successfully. All videos need to be re-indexed.",
            "corruption_fixed": True,
            "videos_marked_not_indexed": mark_videos_not_indexed
        }
        
    except Exception as error:
        error_msg = f"Failed to fix collection: {str(error)}"
        logger.error(f"❌ {error_msg}")
        logger.exception("Full error traceback:")
        
        if db_session and should_close_db:
            db_session.rollback()
        
        return {
            "status": "error",
            "message": error_msg,
            "corruption_fixed": False,
            "error": str(error)
        }
        
    finally:
        if db_session and should_close_db:
            db_session.close()


def main():
    """Main function for standalone script execution."""
    print("\n" + "=" * 60)
    print("Qdrant Collection Fix Script")
    print("=" * 60)
    print("\n⚠️  WARNING: This will DELETE all indexed data in Qdrant collection!")
    print("   All videos will need to be re-indexed after this operation.")
    print()
    
    # Check for force flag
    force = "--force" in sys.argv or "-f" in sys.argv
    
    if force:
        print("⚠️  Force mode enabled - will recreate collection even if healthy\n")
    else:
        response = input("Do you want to continue? (yes/no): ").strip().lower()
        if response not in ['yes', 'y']:
            print("❌ Operation cancelled.")
            sys.exit(0)
        print()
    
    # Run the fix script
    result = fix_qdrant_collection_script(force_recreate=force)
    
    # Print result
    print("\n" + "=" * 60)
    if result.get("status") == "success":
        print("✅ SUCCESS!")
        print(f"   {result.get('message', 'Collection fixed successfully')}")
    else:
        print("❌ ERROR!")
        print(f"   {result.get('message', 'Failed to fix collection')}")
        if result.get("error"):
            print(f"   Error: {result.get('error')}")
    print("=" * 60 + "\n")
    
    sys.exit(0 if result.get("status") == "success" else 1)


if __name__ == "__main__":
    main()

