from typing import List, Dict, Any, Optional, Union
import numpy as np
import time
from app.db.qdrant_client import QdrantVectorStore
from app.ml.embeddings.embedder import get_embedder
from app.ml.utils.query_processor import get_query_processor
from app.core.utils import get_logger
from app.core.config import get_settings

settings = get_settings()
logger = get_logger(__name__)


class RetrievalService:
    def __init__(
        self,
        similarity_threshold: float = 0.7,
        default_top_k: int = 10,
        max_top_k: int = 100
    ):
        self.vector_store = QdrantVectorStore(use_memory=settings.QDRANT_USE_MEMORY)
        self.embedder = get_embedder()
        self.query_processor = get_query_processor()
        self.similarity_threshold = similarity_threshold
        self.default_top_k = default_top_k
        self.max_top_k = max_top_k
        
    def generate_query_embedding(self, query_text: str) -> np.ndarray:
        if not query_text or not query_text.strip():
            logger.warning("Empty query text provided")
            return np.zeros(self.embedder.get_dimension())
        
        embedding = self.embedder.embed_text(query_text)
        
        # Validate embedding dimension
        expected_dim = self.embedder.get_dimension()
        if embedding.shape[0] != expected_dim:
            logger.error(
                f"Embedding dimension mismatch: expected {expected_dim}, got {embedding.shape[0]}"
            )
            # Return zero vector of correct size as fallback
            return np.zeros(expected_dim)
        
        # Ensure it's a 1D array
        if len(embedding.shape) > 1:
            embedding = embedding.flatten()
        
        return embedding
    
    def search(
        self,
        query: Union[str, np.ndarray, List[float]],
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        video_id: Optional[int] = None,
        youtube_video_id: Optional[str] = None,
        channel_name: Optional[str] = None,
        min_confidence: Optional[float] = None,
        user_id: Optional[int] = None,
        transcript_language: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        start_time = time.time()
        
        if top_k is None:
            top_k = self.default_top_k
        top_k = min(top_k, self.max_top_k)
        
        if similarity_threshold is None:
            similarity_threshold = self.similarity_threshold
        
        if isinstance(query, str):
            processed = self.query_processor.process_query(query, transcript_language=transcript_language)
            processed_query = processed["processed_query"]
            
            if processed["translation_used"]:
                logger.info(
                    f"Query translated: '{query[:50]}...' -> '{processed_query[:50]}...' "
                    f"({processed['query_language']} -> {processed['transcript_language']})"
                )
            
            query_embedding = self.generate_query_embedding(processed_query)
            logger.debug(f"Generated query embedding: shape={query_embedding.shape}, norm={np.linalg.norm(query_embedding):.4f}")
        elif isinstance(query, np.ndarray):
            query_embedding = query
            # Ensure it's 1D and correct size
            if len(query_embedding.shape) > 1:
                query_embedding = query_embedding.flatten()
        elif isinstance(query, list):
            query_embedding = np.array(query, dtype=np.float32)
            # Ensure it's 1D
            if len(query_embedding.shape) > 1:
                query_embedding = query_embedding.flatten()
        else:
            raise ValueError(f"Unsupported query type: {type(query)}")
        
        # Validate embedding dimension matches vector store
        expected_dim = self.vector_store.vector_size
        if query_embedding.shape[0] != expected_dim:
            error_msg = (
                f"Query embedding dimension mismatch: expected {expected_dim}, "
                f"got {query_embedding.shape[0]}. Query: {query[:50] if isinstance(query, str) else 'vector'}"
            )
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        filter_conditions = {}
        if youtube_video_id is not None and youtube_video_id != "string" and youtube_video_id.strip():
            # Filter by youtube_video_id - now with user_id for proper isolation
            filter_conditions = {"youtube_video_id": str(youtube_video_id).strip()}
            logger.debug(f"Added youtube_video_id filter: {youtube_video_id}")
        elif video_id is not None and video_id > 0:
            # Fallback: restrict to a specific DB video if global id not provided
            filter_conditions = {"video_id": int(video_id)}
            logger.debug(f"Added video_id filter: {int(video_id)} (type: {type(int(video_id))})")
        if channel_name is not None:
            filter_conditions["channel_name"] = channel_name
        # Add user_id filter for proper per-user isolation
        if user_id is not None:
            filter_conditions["user_id"] = int(user_id)
            logger.debug(f"Added user_id filter: {user_id}")
        
        if filter_conditions:
            logger.info(f"Search filters: {filter_conditions}")
        else:
            logger.info("No filters applied, searching across all videos")
        
        try:
            score_threshold = similarity_threshold if similarity_threshold is not None and similarity_threshold > 0 else None
            logger.info(f"Qdrant search: limit={top_k * 2}, score_threshold={score_threshold}")
            
            raw_results = self.vector_store.search(
                query_vector=query_embedding,
                limit=top_k * 2,
                score_threshold=score_threshold,
                filter_conditions=filter_conditions if filter_conditions else None
            )
            
            logger.info(f"Qdrant returned {len(raw_results)} raw results")
            
            results = self._format_results(raw_results, min_confidence)
            
            # Apply strict similarity threshold filtering
            if score_threshold is not None and score_threshold > 0:
                initial_count = len(results)
                results = [
                    r for r in results 
                    if r.get("similarity_score", 0.0) >= score_threshold
                ]
                if initial_count > len(results):
                    logger.info(
                        f"Filtered {initial_count - len(results)} results below threshold {score_threshold}. "
                        f"Keeping {len(results)} results above threshold."
                    )
            
            results = results[:top_k]
            
            search_time = time.time() - start_time
            logger.info(
                f"Search completed: {len(results)} results in {search_time:.3f}s "
                f"(query_length={len(query) if isinstance(query, str) else 'vector'}, "
                f"threshold={score_threshold})"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            raise
    
    def _format_results(
        self,
        raw_results: List[Dict[str, Any]],
        min_confidence: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        formatted = []
        
        for result in raw_results:
            payload = result.get("payload", {})
            score = result.get("score", 0.0)
            
            if min_confidence is not None:
                avg_confidence = payload.get("avg_confidence")
                if avg_confidence is not None and avg_confidence < min_confidence:
                    continue
            
            formatted_result = {
                "chunk_id": payload.get("chunk_id", result.get("id", "")),
                "text": payload.get("text", ""),
                "score": float(score),
                "similarity_score": float(score),
                "start_time": float(payload.get("start_time", 0.0)),
                "end_time": float(payload.get("end_time", 0.0)),
                "duration": float(payload.get("duration", 0.0)),
                "video_id": payload.get("video_id"),
                "youtube_video_id": payload.get("youtube_video_id", ""),
                "chunk_index": payload.get("chunk_index", 0),
                "num_segments": payload.get("num_segments", 0),
                "strategy": payload.get("strategy", "hybrid"),
                "metadata": {
                    "channel_name": payload.get("channel_name", ""),
                    "video_title": payload.get("video_title", ""),
                    "avg_confidence": payload.get("avg_confidence"),
                    "text_length": payload.get("text_length", 0),
                    "created_at": payload.get("created_at", "")
                }
            }
            
            formatted.append(formatted_result)
        
        formatted.sort(key=lambda x: x["score"], reverse=True)
        return formatted
    
    def search_multiple_queries(
        self,
        queries: List[str],
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        video_id: Optional[int] = None,
        aggregate: bool = True
    ) -> Union[List[Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
        all_results = {}
        
        for query in queries:
            results = self.search(
                query=query,
                top_k=top_k,
                similarity_threshold=similarity_threshold,
                video_id=video_id
            )
            all_results[query] = results
        
        if aggregate:
            return self._aggregate_results(list(all_results.values()), top_k or self.default_top_k)
        
        return all_results
    
    def _aggregate_results(
        self,
        result_lists: List[List[Dict[str, Any]]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        seen_chunks = {}
        
        for result_list in result_lists:
            for result in result_list:
                chunk_id = result.get("chunk_id")
                if chunk_id:
                    if chunk_id not in seen_chunks:
                        seen_chunks[chunk_id] = result
                    else:
                        existing_score = seen_chunks[chunk_id]["score"]
                        new_score = result["score"]
                        if new_score > existing_score:
                            seen_chunks[chunk_id] = result
        
        aggregated = list(seen_chunks.values())
        aggregated.sort(key=lambda x: x["score"], reverse=True)
        
        return aggregated[:top_k]
    
    def get_similar_chunks(
        self,
        chunk_id: str,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        same_video_only: bool = False
    ) -> List[Dict[str, Any]]:
        try:
            points = self.vector_store.get_points_by_ids(
                point_ids=[chunk_id],
                with_payload=True,
                with_vectors=True
            )
            
            if not points:
                logger.warning(f"Chunk {chunk_id} not found")
                return []
            
            point_data = points[0]
            vector = point_data.get("vector")
            payload = point_data.get("payload", {})
            
            if vector is None:
                logger.warning(f"Chunk {chunk_id} has no vector")
                return []
            
            video_id = payload.get("video_id") if same_video_only else None
            
            results = self.search(
                query=vector,
                top_k=(top_k or self.default_top_k) + 1,
                similarity_threshold=similarity_threshold,
                video_id=video_id
            )
            
            results = [r for r in results if r.get("chunk_id") != chunk_id]
            return results[:top_k or self.default_top_k]
            
        except Exception as e:
            logger.error(f"Failed to get similar chunks: {str(e)}")
            return []
    
    def close(self):
        if hasattr(self.vector_store, 'close'):
            self.vector_store.close()


def get_retrieval_service(
    similarity_threshold: float = 0.7,
    default_top_k: int = 10
) -> RetrievalService:
    return RetrievalService(
        similarity_threshold=similarity_threshold,
        default_top_k=default_top_k
    )

