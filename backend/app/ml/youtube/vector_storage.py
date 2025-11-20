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
        self.vector_store = QdrantVectorStore(use_memory=False)
        
    def check_duplicate_video(
        self,
        db: Session,
        video_id: int,
        youtube_video_id: str
    ) -> Tuple[bool, Optional[int]]:

        try:
            # Check if video exists and is already indexed
            video = db.query(YouTubeVideo).filter(
                YouTubeVideo.video_id == youtube_video_id
            ).first()
            
            if video:
                # Check if video has chunks and is indexed
                if video.is_indexed and video.total_chunks > 0:
                    # Verify in Qdrant
                    try:
                        count = self.vector_store.count_points(
                            filter_conditions={"youtube_video_id": youtube_video_id}
                        )
                        if count > 0:
                            logger.info(
                                f"Video {youtube_video_id} already indexed in Qdrant "
                                f"({count} points found)"
                            )
                            return True, video.id
                    except Exception as e:
                        logger.warning(f"Could not verify Qdrant for duplicate: {str(e)}")
                        # If Qdrant check fails, assume not indexed
                        return False, video.id
                
                return False, video.id  # Video exists but not indexed
            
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
            # Validate chunk has required fields
            embedding = chunk.get("embedding")
            chunk_id = chunk.get("chunk_id")
            
            # Check if embedding exists (handle numpy array case)
            if embedding is None or chunk_id is None:
                logger.warning(f"Skipping chunk without embedding or chunk_id")
                continue
            
            # Convert numpy array to list if needed
            if isinstance(embedding, np.ndarray):
                embedding = embedding.tolist()
            
            # Validate embedding dimension
            if len(embedding) != settings.VECTOR_SIZE:
                logger.error(
                    f"Chunk {chunk.get('chunk_id')} has wrong embedding dimension: "
                    f"{len(embedding)} (expected {settings.VECTOR_SIZE})"
                )
                continue
            
            # Prepare comprehensive metadata payload
            payload = {
                "video_id": chunk.get("video_id"),
                "youtube_video_id": video_metadata.get("youtube_video_id", ""),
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
                "created_at": datetime.utcnow().isoformat(),
            }
            
            # Add optional fields if present
            if chunk.get("avg_confidence") is not None:
                payload["avg_confidence"] = float(chunk.get("avg_confidence"))
            
            if chunk.get("chunk_priority") is not None:
                payload["chunk_priority"] = int(chunk.get("chunk_priority"))
            
            # Add video metadata
            if video_metadata.get("channel_name"):
                payload["channel_name"] = video_metadata["channel_name"]
            
            if video_metadata.get("title"):
                payload["video_title"] = video_metadata["title"]
            
            if video_metadata.get("duration_seconds"):
                payload["video_duration"] = int(video_metadata["duration_seconds"])
            
            prepared_chunks.append({
                "id": str(chunk.get("chunk_id")),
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
        
        # Prepare chunks for indexing
        prepared_chunks = self.prepare_chunks_for_indexing(chunks, video_metadata)
        
        if not prepared_chunks:
            return {
                "success": False,
                "indexed_count": 0,
                "failed_count": len(chunks),
                "errors": ["No valid chunks after preparation"]
            }
        
        # Ensure collection exists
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
        
        # Batch insertion with error recovery
        total_indexed = 0
        total_failed = 0
        errors = []
        failed_chunks = []
        
        total_batches = (len(prepared_chunks) + self.batch_size - 1) // self.batch_size
        
        for batch_idx in range(0, len(prepared_chunks), self.batch_size):
            batch = prepared_chunks[batch_idx:batch_idx + self.batch_size]
            batch_num = (batch_idx // self.batch_size) + 1
            
            # Retry logic for batch insertion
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
                    self.vector_store._get_client().upsert(
                        collection_name=self.vector_store.collection_name,
                        points=points,
                        wait=True
                    )
                    
                    total_indexed += len(batch)
                    batch_success = True
                    logger.info(
                        f"Batch {batch_num}/{total_batches}: Successfully indexed "
                        f"{len(batch)} chunks ({total_indexed}/{len(prepared_chunks)} total)"
                    )
                    break
                    
                except Exception as e:
                    last_error = e
                    logger.warning(
                        f"Batch {batch_num} insertion failed (attempt {retry}/{self.max_retries}): {str(e)}"
                    )
                    if retry < self.max_retries:
                        import time
                        time.sleep(0.5 * retry)  # Exponential backoff
            
            if not batch_success:
                # Batch failed, try individual insertion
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
                        total_failed += 1
                        failed_chunks.append(chunk["id"])
                        errors.append(f"Chunk {chunk['id']}: {str(e)}")
                        logger.error(f"Failed to index chunk {chunk['id']}: {str(e)}")
        
        # Update video status if provided
        if db and video_id:
            try:
                video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
                if video:
                    if total_indexed > 0:
                        video.is_indexed = True
                    db.commit()
            except Exception as e:
                logger.warning(f"Failed to update video status: {str(e)}")
        
        # Verification
        verification_result = None
        if self.verify_after_insert and total_indexed > 0:
            verification_result = self.verify_storage(
                video_metadata.get("youtube_video_id"),
                expected_count=total_indexed
            )
        
        result = {
            "success": total_indexed > 0,
            "indexed_count": total_indexed,
            "failed_count": total_failed,
            "total_chunks": len(chunks),
            "errors": errors[:10] if errors else [],  # Limit errors
            "verification": verification_result
        }
        
        if failed_chunks:
            result["failed_chunk_ids"] = failed_chunks[:20]  # Limit failed IDs
        
        return result
    
    def verify_storage(
        self,
        youtube_video_id: str,
        expected_count: Optional[int] = None
    ) -> Dict[str, Any]:

        try:
            # Count points for this video
            actual_count = self.vector_store.count_points(
                filter_conditions={"youtube_video_id": youtube_video_id}
            )
            
            # Sample retrieval to verify data integrity
            sample_results = self.vector_store.search(
                query_vector=[0.0] * settings.VECTOR_SIZE,  # Dummy vector
                limit=min(5, actual_count),
                filter_conditions={"youtube_video_id": youtube_video_id}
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
        youtube_video_id: str
    ) -> bool:

        try:

            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            # Scroll to get all point IDs
            client = self.vector_store._get_client()
            self.vector_store.ensure_collection_exists()
            
            filter_condition = Filter(
                must=[
                    FieldCondition(
                        key="youtube_video_id",
                        match=MatchValue(value=youtube_video_id)
                    )
                ]
            )
            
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
        """Close vector store connection"""
        if self.vector_store:
            self.vector_store.close()

