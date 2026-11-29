from typing import List, Dict, Any, Optional, Union
import numpy as np
import os
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    CollectionStatus,
    HnswConfigDiff,
    OptimizersConfigDiff,
)
from qdrant_client.http import models
from qdrant_client.http.exceptions import UnexpectedResponse
import time
from contextlib import contextmanager
from datetime import datetime
import uuid

from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)


YOUTUBE_TRANSCRIPT_METADATA_SCHEMA = {
    "video_id": int,
    "youtube_video_id": str,
    "chunk_id": str,
    "chunk_index": int,
    "text": str,
    "start_time": float,
    "end_time": float,
    "duration": float,
    "timestamp": float,
    "num_segments": int,
    "avg_confidence": float,
    "chunk_priority": int,
    "strategy": str,
    "text_length": int,
    "channel_name": str,
    "video_title": str,
    "created_at": str,
}


class QdrantConnectionError(Exception):
    """Custom exception for Qdrant connection errors"""
    pass


class QdrantCollectionError(Exception):
    """Custom exception for Qdrant collection errors"""
    pass


_shared_memory_client: Optional[QdrantClient] = None
_memory_client_lock = None

class QdrantVectorStore:

    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        collection_name: Optional[str] = None,
        vector_size: Optional[int] = None,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        pool_size: int = 10,
        use_memory: bool = False
    ):
        self.use_memory = use_memory or os.getenv("QDRANT_USE_MEMORY", "false").lower() == "true"
        self.host = host or settings.QDRANT_HOST
        self.port = port or settings.QDRANT_PORT
        self.collection_name = collection_name or settings.YOUTUBE_COLLECTION_NAME
        self.vector_size = vector_size or settings.VECTOR_SIZE
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.pool_size = pool_size
        
        self._client: Optional[QdrantClient] = None
        self._connection_attempts = 0
        self._max_connection_attempts = 3
        self._last_health_check = 0
        self._health_check_interval = 60
        
        if self.use_memory:
            logger.info(
                f"Initializing Qdrant client in MEMORY mode, "
                f"collection: {self.collection_name}, vector_size: {self.vector_size}"
            )
        else:
            logger.info(
                f"Initializing Qdrant client: {self.host}:{self.port}, "
                f"collection: {self.collection_name}, vector_size: {self.vector_size}"
            )
    
    def _get_client(self) -> QdrantClient:

        current_time = time.time()
        
        if self._client is not None:
            if current_time - self._last_health_check < self._health_check_interval:
                return self._client
            
            try:
                self._client.get_collections()
                self._last_health_check = current_time
                return self._client
            except Exception as e:
                logger.warning(f"Existing connection failed health check, reconnecting: {str(e)}")
                self._client = None
        for attempt in range(1, self._max_connection_attempts + 1):
            try:
                if self.use_memory:
                    global _shared_memory_client
                    if _shared_memory_client is None:
                        qdrant_path = str(settings.DATA_DIR / "qdrant_local")
                        logger.info(f"Creating shared Qdrant local persistent client at {qdrant_path} (attempt {attempt}/{self._max_connection_attempts})")
                        _shared_memory_client = QdrantClient(path=qdrant_path)
                        logger.info("Shared local persistent Qdrant client created successfully")
                    else:
                        logger.debug("Reusing existing shared local persistent Qdrant client")
                    self._client = _shared_memory_client
                else:
                    logger.info(f"Connecting to Qdrant at {self.host}:{self.port} (attempt {attempt}/{self._max_connection_attempts}), prefer_grpc={settings.QDRANT_PREFER_GRPC}")
                    self._client = QdrantClient(
                        host=self.host,
                        port=self.port,
                        grpc_port=getattr(settings, 'QDRANT_GRPC_PORT', 6334),
                        timeout=self.timeout,
                        prefer_grpc=getattr(settings, 'QDRANT_PREFER_GRPC', False),
                    )
                
                self._client.get_collections()
                self._last_health_check = current_time
                self._connection_attempts = 0
                logger.info("Successfully connected to Qdrant")
                return self._client
                
            except Exception as e:
                self._connection_attempts = attempt
                logger.error(f"Connection attempt {attempt} failed: {str(e)}")
                
                if attempt < self._max_connection_attempts:
                    delay = self.retry_delay * (2 ** (attempt - 1))
                    logger.info(f"Retrying in {delay:.1f} seconds...")
                    time.sleep(delay)
                else:
                    raise QdrantConnectionError(
                        f"Failed to connect to Qdrant after {self._max_connection_attempts} attempts: {str(e)}"
                    )
        
        raise QdrantConnectionError("Failed to establish Qdrant connection")
    
    @contextmanager
    def _retry_operation(self, operation_name: str):
        last_exception = None
        
        for attempt in range(1, self.max_retries + 1):
            try:
                yield
                return
            except (StopIteration, GeneratorExit, KeyboardInterrupt, SystemExit):
                # These exceptions should propagate immediately without retry
                raise
            except RuntimeError as e:
                # Handle "generator didn't stop after throw()" error
                if "generator didn't stop" in str(e):
                    logger.error(
                        f"{operation_name} failed with generator error (attempt {attempt}/{self.max_retries}). "
                        f"This usually indicates a Qdrant server issue. Error: {str(e)}"
                    )
                    if attempt < self.max_retries:
                        delay = self.retry_delay * (2 ** (attempt - 1))
                        time.sleep(delay)
                        # Try to reconnect
                        self._client = None
                        continue
                    else:
                        raise QdrantConnectionError(
                            f"{operation_name} failed: Qdrant server may have data corruption. "
                            f"Try restarting Qdrant or recreating the collection."
                        ) from e
                raise
            except Exception as e:
                last_exception = e
                error_str = str(e)
                
                # Check for Qdrant server errors (corruption indicators)
                is_corruption_error = (
                    "OutputTooSmall" in error_str or 
                    "Internal Server Error" in error_str or
                    "panicked" in error_str.lower() or
                    "task.*panicked" in error_str.lower()
                )
                
                if is_corruption_error:
                    logger.error(
                        f"{operation_name} failed with Qdrant corruption error (attempt {attempt}/{self.max_retries}): {error_str[:200]}"
                    )
                    
                    # If this is the first attempt, try to fix collection corruption
                    if attempt == 1:
                        try:
                            logger.warning("Attempting to fix collection corruption...")
                            self._fix_collection_corruption()
                            # Wait a bit for collection to stabilize
                            time.sleep(1.0)
                            # Reconnect
                            self._client = None
                            continue
                        except Exception as fix_error:
                            logger.error(f"Failed to fix collection corruption: {str(fix_error)}")
                    
                    if attempt < self.max_retries:
                        delay = self.retry_delay * (2 ** (attempt - 1))
                        logger.info(f"Retrying in {delay:.1f} seconds...")
                        time.sleep(delay)
                        # Try to reconnect
                        self._client = None
                        continue
                    else:
                        raise QdrantConnectionError(
                            f"{operation_name} failed: Qdrant collection corruption detected. "
                            f"Please use the script: python -m backend.scripts.reindex_youtube_video to rebuild the collection. "
                            f"Error: {error_str[:200]}"
                        ) from e
                else:
                    logger.warning(
                        f"{operation_name} failed (attempt {attempt}/{self.max_retries}): {error_str[:200]}"
                    )
                    if attempt < self.max_retries:
                        delay = self.retry_delay * (2 ** (attempt - 1))
                        time.sleep(delay)
                        continue
                    else:
                        logger.error(f"{operation_name} failed after {self.max_retries} attempts")
                        if last_exception is not None:
                            raise last_exception from last_exception
        
        if last_exception is not None:
            raise last_exception
        raise RuntimeError(f"{operation_name} failed: unexpected error")
    
    def _fix_collection_corruption(self) -> bool:
        """
        Attempt to fix collection corruption by recreating it.
        This will DELETE all data in the collection!
        
        Returns:
            True if collection was recreated, False otherwise
        """
        try:
            logger.warning(f"Attempting to fix corrupted collection: {self.collection_name}")
            client = self._get_client()
            
            # Check if collection exists
            collections = client.get_collections()
            collection_exists = any(
                col.name == self.collection_name 
                for col in collections.collections
            )
            
            if collection_exists:
                try:
                    logger.warning(f"Deleting corrupted collection: {self.collection_name}")
                    client.delete_collection(self.collection_name)
                    time.sleep(1.0)
                except Exception as del_err:
                    logger.warning(f"Could not delete collection: {del_err}")
            
            # Recreate collection
            logger.info(f"Recreating collection: {self.collection_name}")
            self.create_collection(recreate=False)
            logger.info(f"Collection {self.collection_name} recreated successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to fix collection corruption: {str(e)}")
            return False
    
    def check_collection_health(self) -> Dict[str, Any]:
        """
        Check collection health and detect corruption.
        
        Returns:
            Dictionary with health status and corruption detection
        """
        try:
            client = self._get_client()
            
            # Check if collection exists
            collections = client.get_collections()
            collection_exists = any(
                col.name == self.collection_name 
                for col in collections.collections
            )
            
            if not collection_exists:
                return {
                    "healthy": False,
                    "exists": False,
                    "corruption_detected": False,
                    "error": "Collection does not exist"
                }
            
            # Try to get collection info (this will fail if corrupted)
            try:
                collection_info = client.get_collection(self.collection_name)
                points_count = collection_info.points_count
                
                # Try a simple operation to detect corruption
                # Try to scroll a small number of points
                try:
                    scroll_result = client.scroll(
                        collection_name=self.collection_name,
                        limit=1,
                        with_payload=False,
                        with_vectors=False
                    )
                    corruption_detected = False
                except Exception as scroll_error:
                    error_str = str(scroll_error)
                    corruption_detected = (
                        "OutputTooSmall" in error_str or
                        "panicked" in error_str.lower() or
                        "task.*panicked" in error_str.lower()
                    )
                    if corruption_detected:
                        logger.error(f"Collection corruption detected: {error_str[:200]}")
                
                return {
                    "healthy": not corruption_detected,
                    "exists": True,
                    "corruption_detected": corruption_detected,
                    "points_count": points_count,
                    "status": collection_info.status.value if hasattr(collection_info.status, 'value') else str(collection_info.status)
                }
                
            except Exception as info_error:
                error_str = str(info_error)
                corruption_detected = (
                    "OutputTooSmall" in error_str or
                    "panicked" in error_str.lower() or
                    "task.*panicked" in error_str.lower()
                )
                
                return {
                    "healthy": False,
                    "exists": True,
                    "corruption_detected": corruption_detected,
                    "error": error_str[:200]
                }
                
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "healthy": False,
                "exists": False,
                "corruption_detected": False,
                "error": str(e)
            }
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check Qdrant server health and connection status.
        
        Returns:
            Dictionary with health status information
        """
        try:
            client = self._get_client()
            collections = client.get_collections()
            
            collection_exists = any(
                col.name == self.collection_name 
                for col in collections.collections
            )
            
            return {
                "status": "healthy",
                "host": self.host,
                "port": self.port,
                "connected": True,
                "collection_exists": collection_exists,
                "collection_name": self.collection_name,
                "total_collections": len(collections.collections)
            }
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "host": self.host,
                "port": self.port,
                "connected": False,
                "error": str(e)
            }
    
    def create_collection(
        self,
        collection_name: Optional[str] = None,
        vector_size: Optional[int] = None,
        distance: Distance = Distance.COSINE,
        recreate: bool = False
    ) -> bool:
        collection_name = collection_name or self.collection_name
        vector_size = vector_size or self.vector_size
        
        try:
            client = self._get_client()
            
            # Check if collection exists
            collections = client.get_collections()
            collection_exists = any(
                col.name == collection_name 
                for col in collections.collections
            )
            
            if collection_exists:
                if recreate:
                    logger.info(f"Deleting existing collection: {collection_name}")
                    client.delete_collection(collection_name)
                    time.sleep(0.5)
                else:
                    logger.info(f"Collection {collection_name} already exists")
                    return True
            
            hnsw_config = HnswConfigDiff(
                m=16,
                ef_construct=100,
                full_scan_threshold=10000,
            )
            
            optimizer_config = OptimizersConfigDiff(
                indexing_threshold=20000,
            )
            logger.info(
                f"Creating collection '{collection_name}' with vector_size={vector_size}, "
                f"distance={distance}, HNSW indexing enabled"
            )
            
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance,
                ),
                hnsw_config=hnsw_config,
                optimizers_config=optimizer_config,
            )
            
            max_wait = 10
            wait_time = 0
            while wait_time < max_wait:
                try:
                    collection_info = client.get_collection(collection_name)
                    if collection_info.status == CollectionStatus.GREEN:
                        logger.info(f"Collection '{collection_name}' created successfully")
                        return True
                except Exception:
                    pass
                
                time.sleep(0.5)
                wait_time += 0.5
            
            logger.warning(f"Collection created but status check timed out")
            return True
            
        except Exception as e:
            error_msg = f"Failed to create collection '{collection_name}': {str(e)}"
            logger.error(error_msg)
            raise QdrantCollectionError(error_msg) from e
    
    def ensure_collection_exists(self) -> bool:
        """
        Ensure collection exists, create if it doesn't.
        
        Returns:
            True if collection exists or was created successfully
        """
        try:
            client = self._get_client()
            collections = client.get_collections()
            collection_exists = any(
                col.name == self.collection_name 
                for col in collections.collections
            )
            
            if not collection_exists:
                logger.info(f"Collection '{self.collection_name}' does not exist, creating...")
                created = self.create_collection()
                if created:
                    logger.info(f"Collection '{self.collection_name}' created successfully. Ready for indexing.")
                return created
            
            return True
        except Exception as e:
            logger.error(f"Failed to ensure collection exists: {str(e)}")
            raise
    
    def upsert_points(
        self,
        points: List[Dict[str, Any]],
        collection_name: Optional[str] = None
    ) -> bool:
        collection_name = collection_name or self.collection_name
        
        if not points:
            logger.warning("No points provided for upsert")
            return False
        
        try:
            with self._retry_operation("upsert_points"):
                client = self._get_client()
                self.ensure_collection_exists()
                
                # Convert points to PointStruct format
                point_structs = []
                for point in points:
                    point_id = point.get("id")
                    vector = point.get("vector")
                    payload = point.get("payload", {})
                    
                    if point_id is None:
                        logger.warning("Point missing 'id', skipping")
                        continue
                    
                    if vector is None:
                        logger.warning(f"Point {point_id} missing 'vector', skipping")
                        continue
                    
                    # Convert numpy array to list if needed
                    if isinstance(vector, np.ndarray):
                        vector = vector.tolist()
                    
                    # Ensure vector is correct size
                    if len(vector) != self.vector_size:
                        logger.error(
                            f"Point {point_id} has vector size {len(vector)}, "
                            f"expected {self.vector_size}"
                        )
                        continue
                    
                    point_structs.append(
                        PointStruct(
                            id=point_id,
                            vector=vector,
                            payload=payload
                        )
                    )
                
                if not point_structs:
                    logger.error("No valid points to upsert")
                    return False
                
                # Batch upsert
                logger.info(f"Upserting {len(point_structs)} points to collection '{collection_name}'")
                client.upsert(
                    collection_name=collection_name,
                    points=point_structs,
                    wait=True  # Wait for operation to complete
                )
                
                logger.info(f"Successfully upserted {len(point_structs)} points")
                return True
                
        except Exception as e:
            logger.error(f"Failed to upsert points: {str(e)}")
            raise
    
    def index_youtube_chunks(
        self,
        chunks: List[Dict[str, Any]],
        video_metadata: Optional[Dict[str, Any]] = None,
        collection_name: Optional[str] = None,
        batch_size: int = 100
    ) -> Dict[str, Any]:

        collection_name = collection_name or self.collection_name
        video_metadata = video_metadata or {}
        
        if not chunks:
            logger.warning("No chunks provided for indexing")
            return {"indexed_count": 0, "failed_count": 0, "errors": []}
        
        try:
            self.ensure_collection_exists()
        except Exception as e:
            logger.error(f"Failed to ensure collection exists: {str(e)}")
            return {"indexed_count": 0, "failed_count": len(chunks), "errors": [str(e)]}
        
        indexed_count = 0
        failed_count = 0
        errors = []
        
        total_batches = (len(chunks) + batch_size - 1) // batch_size
        logger.info(f"Indexing {len(chunks)} chunks in {total_batches} batches (batch_size={batch_size})")
        
        for batch_idx in range(0, len(chunks), batch_size):
            batch = chunks[batch_idx:batch_idx + batch_size]
            batch_num = (batch_idx // batch_size) + 1
            
            try:
                points = []
                for chunk in batch:
                    try:
                        chunk_id = chunk.get("chunk_id")
                        embedding = chunk.get("embedding")
                        video_id = chunk.get("video_id")
                        
                        if not chunk_id:
                            logger.warning("Chunk missing 'chunk_id', skipping")
                            failed_count += 1
                            continue
                        
                        if embedding is None:
                            logger.warning(f"Chunk {chunk_id} missing 'embedding', skipping")
                            failed_count += 1
                            continue
                        
                        if isinstance(embedding, np.ndarray):
                            embedding = embedding.tolist()
                        
                        if len(embedding) != self.vector_size:
                            logger.error(
                                f"Chunk {chunk_id} has embedding dimension {len(embedding)}, "
                                f"expected {self.vector_size}"
                            )
                            failed_count += 1
                            continue
                        payload = {
                            "video_id": video_id,
                            "youtube_video_id": video_metadata.get("youtube_video_id", ""),
                            "chunk_id": chunk_id,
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
                        
                        if chunk.get("avg_confidence") is not None:
                            payload["avg_confidence"] = float(chunk.get("avg_confidence"))
                        
                        if chunk.get("chunk_priority") is not None:
                            payload["chunk_priority"] = int(chunk.get("chunk_priority"))
                        
                        if video_metadata.get("channel_name"):
                            payload["channel_name"] = video_metadata["channel_name"]
                        
                        if video_metadata.get("title"):
                            payload["video_title"] = video_metadata["title"]
                        
                        if isinstance(chunk_id, (int, str)):
                            point_id = str(chunk_id)
                        else:
                            point_id = f"video_{video_id}_chunk_{chunk.get('chunk_index', 0)}"
                        
                        points.append(
                            PointStruct(
                                id=point_id,
                                vector=embedding,
                                payload=payload
                            )
                        )
                        
                    except Exception as e:
                        logger.error(f"Error processing chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
                        failed_count += 1
                        errors.append(f"Chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
                        continue
                
                if points:
                    with self._retry_operation(f"index_youtube_chunks_batch_{batch_num}"):
                        client = self._get_client()
                        client.upsert(
                            collection_name=collection_name,
                            points=points,
                            wait=True
                        )
                        indexed_count += len(points)
                        logger.info(
                            f"Batch {batch_num}/{total_batches}: Indexed {len(points)} chunks "
                            f"({indexed_count}/{len(chunks)} total)"
                        )
                else:
                    logger.warning(f"Batch {batch_num}: No valid points to index")
                    
            except Exception as e:
                logger.error(f"Error indexing batch {batch_num}: {str(e)}")
                failed_count += len(batch)
                errors.append(f"Batch {batch_num}: {str(e)}")
        
        result = {
            "indexed_count": indexed_count,
            "failed_count": failed_count,
            "total_chunks": len(chunks),
            "errors": errors[:10]  # Limit errors to first 10
        }
        
        if indexed_count > 0:
            logger.info(
                f"Successfully indexed {indexed_count}/{len(chunks)} chunks "
                f"({failed_count} failed)"
            )
        else:
            logger.error(f"Failed to index any chunks: {len(errors)} errors")
        
        return result
    
    def search(
        self,
        query_vector: Union[List[float], np.ndarray],
        limit: int = 10,
        score_threshold: Optional[float] = None,
        filter_conditions: Optional[Dict[str, Any]] = None,
        collection_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:

        collection_name = collection_name or self.collection_name
        
        try:
            with self._retry_operation("search"):
                client = self._get_client()
                self.ensure_collection_exists()
                
                if isinstance(query_vector, np.ndarray):
                    query_vector = query_vector.tolist()
                elif isinstance(query_vector, list):
                    # Ensure it's a flat list of floats
                    query_vector = [float(x) for x in query_vector]
                
                # Validate vector size
                if len(query_vector) != self.vector_size:
                    error_msg = (
                        f"Query vector size mismatch: expected {self.vector_size}, "
                        f"got {len(query_vector)}"
                    )
                    logger.error(error_msg)
                    raise ValueError(error_msg)
                
                search_filter = None
                if filter_conditions:
                    conditions = []
                    for key, value in filter_conditions.items():
                        conditions.append(
                            FieldCondition(
                                key=key,
                                match=MatchValue(value=value)
                            )
                        )
                    if conditions:
                        search_filter = Filter(must=conditions)
                
                collection_info = client.get_collection(collection_name)
                total_points = collection_info.points_count
                logger.info(f"Collection '{collection_name}' has {total_points} total points")
                
                if search_filter:
                    logger.info(f"Search filter: {search_filter}")
                    try:
                        from qdrant_client.models import ScrollRequest
                        scroll_result = client.scroll(
                            collection_name=collection_name,
                            scroll_filter=search_filter,
                            limit=10
                        )
                        filtered_points = len(scroll_result[0])
                        logger.info(f"Filtered points count (sample): {filtered_points}")
                    except Exception as e:
                        logger.warning(f"Could not check filtered points: {str(e)}")
                
                # Ensure query_vector is properly formatted
                if not isinstance(query_vector, list):
                    query_vector = list(query_vector)
                
                # Double-check vector size before search
                if len(query_vector) != self.vector_size:
                    raise ValueError(
                        f"Vector size mismatch: expected {self.vector_size}, got {len(query_vector)}"
                    )
                
                try:
                    results = client.search(
                        collection_name=collection_name,
                        query_vector=query_vector,
                        limit=limit,
                        score_threshold=score_threshold,
                        query_filter=search_filter,
                    )
                except Exception as search_error:
                    error_str = str(search_error)
                    
                    # Check for corruption errors
                    is_corruption = (
                        "OutputTooSmall" in error_str or
                        "panicked" in error_str.lower() or
                        "task.*panicked" in error_str.lower()
                    )
                    
                    if is_corruption:
                        logger.error(
                            f"Qdrant collection corruption detected during search: {error_str[:200]}\n"
                            f"Collection: {collection_name}"
                        )
                        raise QdrantConnectionError(
                            f"Collection corruption detected. Please use the fix script: python -m backend.scripts.fix_qdrant_collection to repair. "
                            f"Error: {error_str[:200]}"
                        ) from search_error
                    
                    # Log detailed error for debugging
                    logger.error(
                        f"Qdrant search error: {error_str}\n"
                        f"Query vector type: {type(query_vector)}, length: {len(query_vector) if hasattr(query_vector, '__len__') else 'N/A'}\n"
                        f"Collection: {collection_name}, Limit: {limit}, Threshold: {score_threshold}"
                    )
                    raise
                
                formatted_results = []
                for result in results:
                    formatted_results.append({
                        "id": result.id,
                        "score": result.score,
                        "payload": result.payload
                    })
                
                logger.info(f"Search returned {len(formatted_results)} results (from {total_points} total points)")
                if len(formatted_results) == 0 and total_points > 0:
                    logger.warning("No results found but collection has points. Possible issues: filter mismatch or low similarity scores")
                return formatted_results
                
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            raise
    
    def delete_points(
        self,
        point_ids: List[Union[str, int]],
        collection_name: Optional[str] = None
    ) -> bool:

        collection_name = collection_name or self.collection_name
        
        if not point_ids:
            logger.warning("No point IDs provided for deletion")
            return False
        
        try:
            with self._retry_operation("delete_points"):
                client = self._get_client()
                self.ensure_collection_exists()
                
                logger.info(f"Deleting {len(point_ids)} points from collection '{collection_name}'")
                client.delete(
                    collection_name=collection_name,
                    points_selector=models.PointIdsList(
                        points=point_ids
                    ),
                    wait=True  # Wait for operation to complete
                )
                
                logger.info(f"Successfully deleted {len(point_ids)} points")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete points: {str(e)}")
            raise
    
    def get_collection_info(
        self,
        collection_name: Optional[str] = None
    ) -> Dict[str, Any]:

        collection_name = collection_name or self.collection_name
        
        try:
            client = self._get_client()
            collection_info = client.get_collection(collection_name)
            
            return {
                "name": collection_name,
                "status": collection_info.status.value if hasattr(collection_info.status, 'value') else str(collection_info.status),
                "points_count": collection_info.points_count,
                "vectors_count": collection_info.vectors_count if hasattr(collection_info, 'vectors_count') else collection_info.points_count,
                "config": {
                    "vector_size": collection_info.config.params.vectors.size if hasattr(collection_info.config.params.vectors, 'size') else None,
                    "distance": collection_info.config.params.vectors.distance.value if hasattr(collection_info.config.params.vectors.distance, 'value') else str(collection_info.config.params.vectors.distance),
                },
                "hnsw_config": {
                    "m": collection_info.config.hnsw_config.m if hasattr(collection_info.config, 'hnsw_config') else None,
                    "ef_construct": collection_info.config.hnsw_config.ef_construct if hasattr(collection_info.config, 'hnsw_config') else None,
                } if hasattr(collection_info.config, 'hnsw_config') else None
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {str(e)}")
            raise
    
    def close(self):
        if self._client is not None:
            try:
                self._client = None
                logger.info("Qdrant client connection closed")
            except Exception as e:
                logger.warning(f"Error closing Qdrant client: {str(e)}")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup"""
        self.close()
    
    def delete_collection(
        self,
        collection_name: Optional[str] = None
    ) -> bool:
        collection_name = collection_name or self.collection_name
        
        try:
            with self._retry_operation("delete_collection"):
                client = self._get_client()
                
                collections = client.get_collections()
                collection_exists = any(
                    col.name == collection_name 
                    for col in collections.collections
                )
                
                if not collection_exists:
                    logger.warning(f"Collection '{collection_name}' does not exist")
                    return False
                
                logger.info(f"Deleting collection '{collection_name}'")
                client.delete_collection(collection_name)
                
                logger.info(f"Successfully deleted collection '{collection_name}'")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete collection: {str(e)}")
            raise
    
    def get_points_by_ids(
        self,
        point_ids: List[Union[str, int]],
        collection_name: Optional[str] = None,
        with_payload: bool = True,
        with_vectors: bool = False
    ) -> List[Dict[str, Any]]:
        collection_name = collection_name or self.collection_name
        
        if not point_ids:
            logger.warning("No point IDs provided")
            return []
        
        try:
            with self._retry_operation("get_points_by_ids"):
                client = self._get_client()
                self.ensure_collection_exists()
                
                results = client.retrieve(
                    collection_name=collection_name,
                    ids=point_ids,
                    with_payload=with_payload,
                    with_vectors=with_vectors
                )
                
                formatted_results = []
                for point in results:
                    formatted_results.append({
                        "id": point.id,
                        "payload": point.payload if with_payload else None,
                        "vector": point.vector if with_vectors else None
                    })
                
                logger.debug(f"Retrieved {len(formatted_results)} points")
                return formatted_results
                
        except Exception as e:
            logger.error(f"Failed to retrieve points: {str(e)}")
            raise
    
    def count_points(
        self,
        collection_name: Optional[str] = None,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> int:

        collection_name = collection_name or self.collection_name
        
        try:
            client = self._get_client()
            self.ensure_collection_exists()
            
            # Build filter if conditions provided
            search_filter = None
            if filter_conditions:
                conditions = []
                for key, value in filter_conditions.items():
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        )
                    )
                if conditions:
                    search_filter = Filter(must=conditions)
            
            if search_filter:
                result = client.scroll(
                    collection_name=collection_name,
                    scroll_filter=search_filter,
                    limit=0,
                    with_payload=False,
                    with_vectors=False
                )
                count = 0
                while True:
                    points, next_page_offset = result
                    count += len(points)
                    if next_page_offset is None:
                        break
                    result = client.scroll(
                        collection_name=collection_name,
                        scroll_filter=search_filter,
                        offset=next_page_offset,
                        limit=1000,
                        with_payload=False,
                        with_vectors=False
                    )
                return count
            else:
                collection_info = client.get_collection(collection_name)
                return collection_info.points_count
                
        except Exception as e:
            logger.error(f"Failed to count points: {str(e)}")
            raise

    def index_pdf_chunks(
        self,
        chunks: List[Dict[str, Any]],
        document_metadata: Optional[Dict[str, Any]] = None,
        collection_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Index PDF chunks into Qdrant"""
        collection_name = collection_name or self.collection_name
        document_metadata = document_metadata or {}
        
        if not chunks:
            logger.warning("No chunks provided for indexing")
            return {"indexed_count": 0, "failed_count": 0, "errors": []}
        
        try:
            self.ensure_collection_exists()
        except Exception as e:
            logger.error(f"Failed to ensure collection exists: {str(e)}")
            return {"indexed_count": 0, "failed_count": len(chunks), "errors": [str(e)]}
        
        indexed_count = 0
        failed_count = 0
        errors = []
        
        # Batch processing
        batch_size = 100
        total_batches = (len(chunks) + batch_size - 1) // batch_size
        
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            
            try:
                points = []
                for chunk in batch:
                    try:
                        chunk_id = chunk.get("chunk_id")
                        embedding = chunk.get("embedding")
                        
                        if not chunk_id:
                            # Generate unique ID if missing
                            chunk_id = str(uuid.uuid4())
                        
                        if embedding is None:
                            logger.warning(f"Chunk {chunk_id} missing embedding, skipping")
                            failed_count += 1
                            continue
                        
                        # Handle numpy arrays
                        if hasattr(embedding, "tolist"):
                            embedding = embedding.tolist()
                        
                        if len(embedding) != self.vector_size:
                            logger.error(
                                f"Chunk {chunk_id} has embedding dimension {len(embedding)}, "
                                f"expected {self.vector_size}"
                            )
                            failed_count += 1
                            continue
                        
                        # Construct payload
                        payload = {
                            "document_filename": document_metadata.get("filename", ""),
                            "document_title": document_metadata.get("title", ""),
                            "chunk_id": chunk_id,
                            "chunk_index": chunk.get("chunk_index", 0),
                            "text": chunk.get("text", ""),
                            "text_length": int(chunk.get("text_length", 0)),
                            "start_time": float(chunk.get("start_time", 0.0)),
                            "end_time": float(chunk.get("end_time", 0.0)),
                            "created_at": datetime.utcnow().isoformat(),
                            "source_type": "pdf"
                        }
                        
                        # Add extra metadata
                        meta = chunk.get("metadata", {})
                        if meta:
                            payload.update(meta)

                        points.append(
                            PointStruct(
                                id=chunk_id,
                                vector=embedding,
                                payload=payload
                            )
                        )
                        
                    except Exception as e:
                        logger.error(f"Error processing chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
                        failed_count += 1
                        errors.append(f"Chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
                        continue
                
                if points:
                    with self._retry_operation(f"index_pdf_chunks_batch_{batch_num}"):
                        client = self._get_client()
                        client.upsert(
                            collection_name=collection_name,
                            points=points,
                            wait=True
                        )
                        indexed_count += len(points)
                        logger.info(
                            f"Batch {batch_num}/{total_batches}: Indexed {len(points)} PDF chunks"
                        )
                else:
                    logger.warning(f"Batch {batch_num}: No valid points to index")
                    
            except Exception as e:
                logger.error(f"Error indexing batch {batch_num}: {str(e)}")
                failed_count += len(batch)
                errors.append(f"Batch {batch_num}: {str(e)}")
        
        result = {
            "indexed_count": indexed_count,
            "failed_count": failed_count,
            "total_chunks": len(chunks),
            "errors": errors[:10]
        }
        
        if indexed_count > 0:
            logger.info(f"Successfully indexed {indexed_count} PDF chunks")
        
        return result