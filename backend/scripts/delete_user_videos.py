
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# Load environment variables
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

from app.db.postgres import SessionLocal
from app.db.models import YouTubeVideo
from app.core.utils import get_logger
from sqlalchemy import desc

logger = get_logger()


def delete_last_videos(user_id: int, count: int = 3, dry_run: bool = False):
    """
    Delete last N videos for a specific user.
    
    Args:
        user_id: User ID whose videos to delete
        count: Number of last videos to delete (default: 3)
        dry_run: If True, only show what would be deleted without actually deleting
    """
    db = SessionLocal()
    try:
        # Find videos for the user, ordered by created_at DESC (newest first)
        videos = db.query(YouTubeVideo).filter(
            YouTubeVideo.user_id == user_id
        ).order_by(
            desc(YouTubeVideo.created_at)
        ).limit(count).all()
        
        if not videos:
            logger.info(f"No videos found for user_id={user_id}")
            return
        
        logger.info("=" * 60)
        logger.info(f"User ID: {user_id}")
        logger.info(f"Found {len(videos)} video(s) to {'show' if dry_run else 'delete'}:")
        logger.info("=" * 60)
        
        for idx, video in enumerate(videos, 1):
            logger.info(f"\n{idx}. Video ID: {video.id}")
            logger.info(f"   YouTube Video ID: {video.video_id}")
            logger.info(f"   Title: {video.title}")
            logger.info(f"   URL: {video.video_url}")
            logger.info(f"   Created At: {video.created_at}")
            logger.info(f"   Transcribed: {video.is_transcribed}")
            logger.info(f"   Downloaded: {video.is_downloaded}")
        
        if dry_run:
            logger.info("\n" + "=" * 60)
            logger.info("DRY RUN MODE - No videos were deleted")
            logger.info("Run without --dry-run flag to actually delete")
            logger.info("=" * 60)
            return
        
        # Ask for confirmation
        logger.info("\n" + "=" * 60)
        logger.warning(f"⚠️  WARNING: This will DELETE {len(videos)} video(s) and ALL related data!")
        logger.warning("This includes:")
        logger.warning("  - Video metadata")
        logger.warning("  - Transcripts")
        logger.warning("  - Embeddings")
        logger.warning("  - Audio files records")
        logger.warning("  - Transcript chunks")
        logger.warning("  - QA history")
        logger.warning("  - Summary history")
        logger.info("=" * 60)
        
        response = input("\nAre you sure you want to delete these videos? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Deletion cancelled.")
            return
        
        # Delete videos (cascade will handle related data)
        deleted_count = 0
        for video in videos:
            try:
                video_id = video.id
                video_title = video.title
                db.delete(video)
                deleted_count += 1
                logger.info(f"✓ Deleted video {video_id}: {video_title}")
            except Exception as e:
                logger.error(f"✗ Failed to delete video {video.id}: {e}")
        
        db.commit()
        logger.info("\n" + "=" * 60)
        logger.info(f"Successfully deleted {deleted_count} video(s) for user_id={user_id}")
        logger.info("=" * 60)
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting videos: {e}", exc_info=True)
        raise
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Delete last N videos for a specific user from database"
    )
    parser.add_argument(
        '--user_id',
        type=int,
        required=True,
        help='User ID whose videos to delete'
    )
    parser.add_argument(
        '--count',
        type=int,
        default=3,
        help='Number of last videos to delete (default: 3)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be deleted without actually deleting'
    )
    
    args = parser.parse_args()
    
    if args.count <= 0:
        logger.error("Count must be greater than 0")
        sys.exit(1)
    
    try:
        delete_last_videos(
            user_id=args.user_id,
            count=args.count,
            dry_run=args.dry_run
        )
    except Exception as e:
        logger.error(f"Script failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


