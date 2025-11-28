from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from datetime import datetime
from app.db.qdrant_client import QdrantVectorStore, QdrantConnectionError, QdrantCollectionError
from app.db.models import YouTubeVideo, YouTubeTranscriptChunk
from app.core.utils import get_logger
from app.core.config import get_settings
from sqlalchemy.orm import Session

settings = get_settings()
logger = get_logger(__name__)


class VectorStorageService:
    """Optimized vector storage service for YouTube transcript chunks"""
    
    def __init__(
        self,
        batch_size: int = 100,
        max_retries: int = 3,
        verify_after_insert: bool = True
    ):
        self.batch_size = batch_size
        self.max_retries = max_retries
        self.verify_after_insert = verify_after_insert
        from app.core.config import get_settings
        settings = get_settings()
        self.vector_store = QdrantVectorStore(use_memory=settings.QDRANT_USE_MEMORY)
        
    def check_duplicate_video(
        self,
        db: Session,
        video_id: int,
        youtube_video_id: str,
        user_id: Optional[int] = None
    ) -> Tuple[bool, Optional[int]]:
        """
        Check if video is already indexed for a specific user.
        If user_id is provided, only checks for that user's video.
        This allows different users to process the same video independently.
        """
        try:
            # Check database for video - must match both video_id AND user_id
            query = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_video_id
            )
            
            if user_id is not None:
                query = query.filter(YouTubeVideo.user_id == user_id)
            
            video = query.first()
            
            if video:
                # Only check if this specific video (with user_id) is indexed
                if video.id == video_id and video.is_indexed and video.total_chunks > 0:
                    try:
                        # Check Qdrant with both youtube_video_id and user_id filter
                        filter_conditions = {"youtube_video_id": youtube_video_id}
                        if user_id is not None:
                            filter_conditions["user_id"] = user_id
                        
                        count = self.vector_store.count_points(
                            filter_conditions=filter_conditions
                        )
                        if count > 0:
                            logger.info(
                                f"Video {youtube_video_id} (user_id={user_id}) already indexed in Qdrant "
                                f"({count} points found)"
                            )
                            return True, video.id
                    except Exception as e:
                        logger.warning(f"Could not verify Qdrant for duplicate: {str(e)}")
                        return False, video.id
                
                return False, video.id
            
            return False, None
            
        except Exception as e:
            logger.error(f"Error checking duplicate video: {str(e)}")
            return False, None
    
    def prepare_chunks_for_indexing(
        self,
        chunks: List[Dict[str, Any]],
        video_metadata: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        prepared_chunks = []
        
        for chunk in chunks:
            embedding = chunk.get("embedding")
            chunk_id = chunk.get("chunk_id")
            
            if embedding is None or chunk_id is None:
                logger.warning(f"Skipping chunk without embedding or chunk_id")
                continue
            
            if isinstance(embedding, np.ndarray):
                embedding = embedding.tolist()
            
            if len(embedding) != settings.VECTOR_SIZE:
                logger.error(
                    f"Chunk {chunk.get('chunk_id')} has wrong embedding dimension: "
                    f"{len(embedding)} (expected {settings.VECTOR_SIZE})"
                )
                continue
            
            payload = {
                "video_id": int(chunk.get("video_id", 0)) if chunk.get("video_id") is not None else 0,
                "youtube_video_id": str(video_metadata.get("youtube_video_id", "")),
                "chunk_id": chunk.get("chunk_id"),
                "chunk_index": chunk.get("chunk_index", 0),
                "text": chunk.get("text", ""),
                "start_time": float(chunk.get("start_time", 0.0)),
                "end_time": float(chunk.get("end_time", 0.0)),
                "duration": float(chunk.get("duration", 0.0)),
                "timestamp": float(chunk.get("start_time", 0.0)),
                "num_segments": int(chunk.get("num_segments", 0)),
                "text_length": int(chunk.get("text_length", 0)),
                "strategy": chunk.get("strategy", "hybrid"),
                "transcript_language": str(video_metadata.get("transcript_language", "en")),
                "created_at": datetime.utcnow().isoformat(),
            }
            
            # Add user_id to payload for filtering per user
            if video_metadata.get("user_id") is not None:
                payload["user_id"] = int(video_metadata["user_id"])
            
            if chunk.get("avg_confidence") is not None:
                payload["avg_confidence"] = float(chunk.get("avg_confidence"))
            
            if chunk.get("chunk_priority") is not None:
                payload["chunk_priority"] = int(chunk.get("chunk_priority"))
            
            if video_metadata.get("channel_name"):
                payload["channel_name"] = video_metadata["channel_name"]
            
            if video_metadata.get("title"):
                payload["video_title"] = video_metadata["title"]
            
            if video_metadata.get("duration_seconds"):
                payload["video_duration"] = int(video_metadata["duration_seconds"])
            
            # Use original chunk_id (UUID) as point ID - Qdrant requires valid UUID or integer
            # Uniqueness is guaranteed by UUID generation, and user_id in payload ensures filtering
            point_id = str(chunk.get("chunk_id"))
            
            # Qdrant accepts UUID strings, integers, or strings that don't look like UUIDs
            # Since chunk_id is already a UUID, we can use it directly
            # The user_id in payload will be used for filtering, not in the point ID
            
            prepared_chunks.append({
                "id": point_id,
                "vector": embedding,
                "payload": payload
            })
        
        return prepared_chunks
    
    def index_chunks_batch(
        self,
        chunks: List[Dict[str, Any]],
        video_metadata: Dict[str, Any],
        db: Optional[Session] = None,
        video_id: Optional[int] = None
    ) -> Dict[str, Any]:

        if not chunks:
            return {
                "success": False,
                "indexed_count": 0,
                "failed_count": 0,
                "errors": ["No chunks provided"]
            }
        
        prepared_chunks = self.prepare_chunks_for_indexing(chunks, video_metadata)
        
        if not prepared_chunks:
            return {
                "success": False,
                "indexed_count": 0,
                "failed_count": len(chunks),
                "errors": ["No valid chunks after preparation"]
            }
        
        try:
            self.vector_store.ensure_collection_exists()
        except Exception as e:
            logger.error(f"Failed to ensure collection exists: {str(e)}")
            return {
                "success": False,
                "indexed_count": 0,
                "failed_count": len(chunks),
                "errors": [f"Collection error: {str(e)}"]
            }
        
        total_indexed = 0
        total_failed = 0
        errors = []
        failed_chunks = []
        
        total_batches = (len(prepared_chunks) + self.batch_size - 1) // self.batch_size
        
        for batch_idx in range(0, len(prepared_chunks), self.batch_size):
            batch = prepared_chunks[batch_idx:batch_idx + self.batch_size]
            batch_num = (batch_idx // self.batch_size) + 1
            
            batch_success = False
            last_error = None
            
            for retry in range(1, self.max_retries + 1):
                try:
                    # Convert to PointStruct format
                    from qdrant_client.models import PointStruct
                    points = [
                        PointStruct(
                            id=chunk["id"],
                            vector=chunk["vector"],
                            payload=chunk["payload"]
                        )
                        for chunk in batch
                    ]
                    
                    # Insert batch
                    client = self.vector_store._get_client()
                    logger.info(f"Using Qdrant client for indexing: memory_mode={self.vector_store.use_memory}")
                    client.upsert(
                        collection_name=self.vector_store.collection_name,
                        points=points,
                        wait=True
                    )
                    collection_info = client.get_collection(self.vector_store.collection_name)
                    logger.info(f"After indexing: Collection has {collection_info.points_count} total points")
                    
                    total_indexed += len(batch)
                    batch_success = True
                    logger.info(
                        f"Batch {batch_num}/{total_batches}: Successfully indexed "
                        f"{len(batch)} chunks ({total_indexed}/{len(prepared_chunks)} total)"
                    )
                    break
                    
                except Exception as e:
                    last_error = e
                    error_str = str(e)
                    
                    # Check if it's a storage corruption error
                    is_storage_error = (
                        "failed to open file" in error_str.lower() or
                        "no such file or directory" in error_str.lower() or
                        "service internal error" in error_str.lower()
                    )
                    
                    if is_storage_error and retry == 1:
                        # Try to recreate collection on first retry if storage error
                        logger.warning(
                            f"Detected Qdrant storage error, attempting to recreate collection..."
                        )
                        try:
                            client = self.vector_store._get_client()
                            # Try to delete and recreate collection
                            try:
                                client.delete_collection(self.vector_store.collection_name)
                                logger.info(f"Deleted corrupted collection: {self.vector_store.collection_name}")
                                import time
                                time.sleep(1.0)  # Wait for deletion to complete
                            except Exception as del_err:
                                logger.warning(f"Could not delete collection (may not exist): {del_err}")
                            
                            # Recreate collection
                            self.vector_store.create_collection(recreate=False)
                            logger.info(f"Recreated collection: {self.vector_store.collection_name}")
                            import time
                            time.sleep(0.5)  # Wait for collection to be ready
                        except Exception as recreate_err:
                            logger.error(f"Failed to recreate collection: {recreate_err}")
                    
                    logger.warning(
                        f"Batch {batch_num} insertion failed (attempt {retry}/{self.max_retries}): {error_str[:200]}"
                    )
                    if retry < self.max_retries:
                        import time
                        time.sleep(0.5 * retry)
            
            if not batch_success:
                logger.warning(f"Batch {batch_num} failed, trying individual insertion...")
                for chunk in batch:
                    try:
                        from qdrant_client.models import PointStruct
                        point = PointStruct(
                            id=chunk["id"],
                            vector=chunk["vector"],
                            payload=chunk["payload"]
                        )
                        self.vector_store._get_client().upsert(
                            collection_name=self.vector_store.collection_name,
                            points=[point],
                            wait=True
                        )
                        total_indexed += 1
                    except Exception as e:
                        error_str = str(e)
                        # Check if it's a storage corruption error
                        is_storage_error = (
                            "failed to open file" in error_str.lower() or
                            "no such file or directory" in error_str.lower() or
                            "service internal error" in error_str.lower()
                        )
                        
                        if is_storage_error:
                            logger.error(
                                f"Qdrant storage corruption detected. "
                                f"Please restart Qdrant server or recreate collection manually. "
                                f"Error: {error_str[:200]}"
                            )
                        
                        total_failed += 1
                        failed_chunks.append(chunk["id"])
                        errors.append(f"Chunk {chunk['id']}: {error_str[:200]}")
                        logger.error(f"Failed to index chunk {chunk['id']}: {error_str[:200]}")
        
        if db and video_id:
            try:
                video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
                if video:
                    if total_indexed > 0:
                        video.is_indexed = True
                    db.commit()
            except Exception as e:
                logger.warning(f"Failed to update video status: {str(e)}")
        
        verification_result = None
        if self.verify_after_insert and total_indexed > 0:
            verification_result = self.verify_storage(
                video_metadata.get("youtube_video_id"),
                expected_count=total_indexed,
                user_id=video_metadata.get("user_id")
            )
        
        result = {
            "success": total_indexed > 0,
            "indexed_count": total_indexed,
            "failed_count": total_failed,
            "total_chunks": len(chunks),
            "errors": errors[:10] if errors else [],
            "verification": verification_result
        }
        
        if failed_chunks:
            result["failed_chunk_ids"] = failed_chunks[:20]
        
        return result
    
    def verify_storage(
        self,
        youtube_video_id: str,
        expected_count: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        try:
            filter_conditions = {"youtube_video_id": youtube_video_id}
            if user_id is not None:
                filter_conditions["user_id"] = user_id
            
            actual_count = self.vector_store.count_points(
                filter_conditions=filter_conditions
            )
            
            # Only search if there are points, otherwise limit=0 causes error
            sample_results = []
            if actual_count > 0:
                sample_results = self.vector_store.search(
                    query_vector=[0.0] * settings.VECTOR_SIZE,
                    limit=min(5, actual_count),
                    filter_conditions=filter_conditions
                )
            
            verification = {
                "verified": True,
                "actual_count": actual_count,
                "expected_count": expected_count,
                "count_match": expected_count is None or actual_count == expected_count,
                "sample_retrieved": len(sample_results),
                "has_metadata": all(
                    result.get("payload") is not None for result in sample_results
                ) if sample_results else False
            }
            
            if expected_count and actual_count != expected_count:
                verification["verified"] = False
                logger.warning(
                    f"Storage verification failed: expected {expected_count}, "
                    f"found {actual_count} points"
                )
            
            return verification
            
        except Exception as e:
            logger.error(f"Storage verification failed: {str(e)}")
            return {
                "verified": False,
                "error": str(e)
            }
    
    def delete_video_chunks(
        self,
        youtube_video_id: str,
        user_id: Optional[int] = None
    ) -> bool:

        try:

            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            # Scroll to get all point IDs
            client = self.vector_store._get_client()
            self.vector_store.ensure_collection_exists()
            
            # Build filter conditions - include user_id if provided
            filter_conditions = [
                FieldCondition(
                    key="youtube_video_id",
                    match=MatchValue(value=youtube_video_id)
                )
            ]
            
            if user_id is not None:
                filter_conditions.append(
                    FieldCondition(
                        key="user_id",
                        match=MatchValue(value=user_id)
                    )
                )
            
            filter_condition = Filter(must=filter_conditions)
            
            point_ids = []
            offset = None
            while True:
                result = client.scroll(
                    collection_name=self.vector_store.collection_name,
                    scroll_filter=filter_condition,
                    offset=offset,
                    limit=100,
                    with_payload=False,
                    with_vectors=False
                )
                points, next_offset = result
                point_ids.extend([point.id for point in points])
                
                if next_offset is None:
                    break
                offset = next_offset
            
            if point_ids:
                self.vector_store.delete_points(point_ids)
                logger.info(f"Deleted {len(point_ids)} points for video {youtube_video_id}")
                return True
            else:
                logger.info(f"No points found for video {youtube_video_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete video chunks: {str(e)}")
            return False
    
    def close(self):
        if self.vector_store:
            self.vector_store.close()

