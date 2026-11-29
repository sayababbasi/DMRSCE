from typing import List, Dict, Any, Optional
import numpy as np
import time
import hashlib
import json
import re

from app.ml.embeddings.embedder import get_embedder
from app.ml.youtube.retrieval_service import RetrievalService
from app.core.config import get_settings
from app.core.utils import get_logger

# New Advanced RAG imports
from qdrant_client.models import Filter, FieldCondition, MatchValue
from app.db.postgres import SessionLocal
from app.db.models import Workspace, PDFDocument, YouTubeVideo, PDFChunk, YouTubeTranscriptChunk
from app.db.qdrant_client import QdrantVectorStore
from app.ml.rag.hybrid_search import BM25Indexer, reciprocal_rank_fusion
from app.ml.rag.hyde import HyDEGenerator
from app.ml.rag.cross_reranker import NeuralReranker
from app.ml.rag.compressor import ContextCompressor

settings = get_settings()
logger = get_logger(__name__)


class QueryProcessor:
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'what', 'which', 'who', 'whom', 'whose',
            'where', 'when', 'why', 'how', 'i', 'you', 'he', 'she', 'it', 'we',
            'they', 'me', 'him', 'her', 'us', 'them'
        }
    
    def preprocess_query(self, query: str) -> Dict[str, Any]:
        if not query or not query.strip():
            return {
                "original": "",
                "cleaned": "",
                "keywords": [],
                "entities": [],
                "intent": "general",
                "query_type": "unknown"
            }
        
        original = query.strip()
        cleaned = self._clean_text(original)
        keywords = self._extract_keywords(cleaned)
        entities = self._extract_entities(cleaned)
        intent = self._detect_intent(cleaned)
        query_type = self._classify_query_type(cleaned)
        
        return {
            "original": original,
            "cleaned": cleaned,
            "keywords": keywords,
            "entities": entities,
            "intent": intent,
            "query_type": query_type,
            "length": len(cleaned.split()),
            "is_question": cleaned.strip().endswith('?')
        }
    
    def _clean_text(self, text: str) -> str:
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s\?]', '', text)
        return text.strip().lower()
    
    def _extract_keywords(self, text: str) -> List[str]:
        words = text.split()
        keywords = [w for w in words if w not in self.stop_words and len(w) > 2]
        return keywords[:10]
    
    def _extract_entities(self, text: str) -> List[str]:
        entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        numbers = re.findall(r'\b\d+\b', text)
        time_refs = re.findall(r'\b\d+:\d+\b', text)
        return list(set(entities + numbers + time_refs))
    
    def _detect_intent(self, text: str) -> str:
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['what', 'explain', 'describe', 'tell me']):
            return "explanation"
        elif any(word in text_lower for word in ['how', 'way', 'method', 'process']):
            return "how_to"
        elif any(word in text_lower for word in ['why', 'reason', 'because', 'cause']):
            return "reasoning"
        elif any(word in text_lower for word in ['when', 'time', 'date', 'period']):
            return "temporal"
        elif any(word in text_lower for word in ['where', 'location', 'place']):
            return "location"
        elif any(word in text_lower for word in ['who', 'person', 'people']):
            return "person"
        else:
            return "general"
    
    def _classify_query_type(self, text: str) -> str:
        text_lower = text.lower()
        
        if '?' in text:
            return "question"
        elif any(word in text_lower for word in ['summary', 'summarize', 'overview']):
            return "summary"
        elif any(word in text_lower for word in ['list', 'all', 'every']):
            return "list"
        else:
            return "search"
    
    def expand_query(self, query: str, max_expansions: int = 3) -> List[str]:
        expansions = [query]
        keywords = self._extract_keywords(query.lower())
        if keywords and len(keywords) > 1:
            keyword_query = ' '.join(keywords[:5])
            if keyword_query != query.lower():
                expansions.append(keyword_query)
        if not query.strip().endswith('?'):
            expansions.append(query + '?')
        return expansions[:max_expansions]


class Reranker:
    def __init__(self):
        self.embedder = get_embedder()
    
    def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_k: Optional[int] = None,
        diversity_weight: float = 0.1
    ) -> List[Dict[str, Any]]:
        if not results:
            return []
        
        if len(results) == 1:
            return results
        
        query_embedding = self.embedder.embed_text(query)
        
        for result in results:
            base_score = result.get("similarity_score", 0.0)
            text = result.get("text", "").lower()
            query_lower = query.lower()
            query_words = set(query_lower.split())
            text_words = set(text.split())
            keyword_overlap = len(query_words & text_words) / max(len(query_words), 1)
            start_time = result.get("start_time", 0.0)
            position_bonus = max(0, 1.0 - (start_time / 3600.0))
            text_length = len(text.split())
            length_score = 1.0
            if text_length < 10:
                length_score = 0.7
            elif text_length > 200:
                length_score = 0.9
            metadata = result.get("metadata", {})
            confidence = metadata.get("avg_confidence", 1.0) if metadata else 1.0
            enhanced_score = (
                base_score * 0.5 +
                keyword_overlap * 0.2 +
                position_bonus * 0.01 +
                length_score * 0.1 +
                confidence * 0.1
            )
            
            result["rerank_score"] = enhanced_score
            result["keyword_overlap"] = keyword_overlap
        
        reranked = sorted(results, key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        if diversity_weight > 0:
            reranked = self._apply_diversity(reranked, diversity_weight)
        if top_k:
            reranked = reranked[:top_k]
        
        return reranked
    
    def _apply_diversity(
        self,
        results: List[Dict[str, Any]],
        diversity_weight: float
    ) -> List[Dict[str, Any]]:
        if len(results) <= 1:
            return results
        
        selected = [results[0]]
        remaining = results[1:]
        
        while remaining and len(selected) < len(results):
            best_idx = 0
            best_score = -1
            
            for idx, candidate in enumerate(remaining):
                relevance = candidate.get("rerank_score", 0.0)
                min_similarity = 1.0
                for selected_item in selected:
                    selected_text = set(selected_item.get("text", "").lower().split())
                    candidate_text = set(candidate.get("text", "").lower().split())
                    similarity = len(selected_text & candidate_text) / max(len(selected_text | candidate_text), 1)
                    min_similarity = min(min_similarity, similarity)
                diversity = 1.0 - min_similarity
                mmr_score = relevance - (diversity_weight * (1 - diversity))
                
                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = idx
            
            selected.append(remaining.pop(best_idx))
        
        return selected


class ContextOptimizer:
    def __init__(self, max_tokens: int = 3000):
        self.max_tokens = max_tokens
    
    def optimize_context(
        self,
        chunks: List[Dict[str, Any]],
        query: str,
        max_tokens: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        if not chunks:
            return []
        
        max_tokens = max_tokens or self.max_tokens
        
        for chunk in chunks:
            text = chunk.get("text", "")
            chunk["estimated_tokens"] = len(text) // 4
        
        selected = []
        total_tokens = 0
        sorted_chunks = sorted(
            chunks,
            key=lambda x: x.get("rerank_score", x.get("similarity_score", 0.0)),
            reverse=True
        )
        
        for chunk in sorted_chunks:
            chunk_tokens = chunk.get("estimated_tokens", 0)
            if total_tokens + chunk_tokens <= max_tokens:
                selected.append(chunk)
                total_tokens += chunk_tokens
            elif total_tokens == 0:
                truncated = self._truncate_chunk(chunk, max_tokens)
                if truncated:
                    selected.append(truncated)
                    break
        
        selected = self._ensure_temporal_coherence(selected)
        
        return selected
    
    def _truncate_chunk(self, chunk: Dict[str, Any], max_tokens: int) -> Optional[Dict[str, Any]]:
        text = chunk.get("text", "")
        max_chars = max_tokens * 4
        
        if len(text) <= max_chars:
            return chunk
        
        truncated = text[:max_chars]
        last_period = truncated.rfind('.')
        if last_period > max_chars * 0.8:
            truncated = truncated[:last_period + 1]
        else:
            truncated = truncated[:max_chars] + "..."
        
        chunk_copy = chunk.copy()
        chunk_copy["text"] = truncated
        chunk_copy["truncated"] = True
        
        return chunk_copy
    
    def _ensure_temporal_coherence(
        self,
        chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        if len(chunks) <= 1:
            return chunks
        
        sorted_chunks = sorted(chunks, key=lambda x: x.get("start_time", 0.0))
        groups = []
        current_group = [sorted_chunks[0]]
        
        for chunk in sorted_chunks[1:]:
            last_end = current_group[-1].get("end_time", 0.0)
            current_start = chunk.get("start_time", 0.0)
            if current_start - last_end < 60.0:
                current_group.append(chunk)
            else:
                groups.append(current_group)
                current_group = [chunk]
        
        if current_group:
            groups.append(current_group)
        
        result = []
        for group in groups:
            result.extend(group)
        
        return result


class RAGRetrievalEngine:
    def __init__(
        self,
        similarity_threshold: float = 0.6,
        default_top_k: int = 10,
        rerank_top_k: int = 5,
        use_query_expansion: bool = True,
        use_reranking: bool = True,
        use_diversity: bool = True,
        cache_size: int = 100
    ):
        self.query_processor = QueryProcessor()
        self.reranker = NeuralReranker()
        self.compressor = ContextCompressor()
        self.hyde = HyDEGenerator()
        
        self.vector_store_pdf = QdrantVectorStore(collection_name=settings.COLLECTION_NAME, use_memory=settings.QDRANT_USE_MEMORY)
        self.vector_store_yt = QdrantVectorStore(collection_name=settings.YOUTUBE_COLLECTION_NAME, use_memory=settings.QDRANT_USE_MEMORY)
        
        self.context_optimizer = ContextOptimizer()
        
        self.use_query_expansion = use_query_expansion
        self.use_reranking = use_reranking
        self.use_diversity = use_diversity
        self.rerank_top_k = rerank_top_k
        self.default_top_k = default_top_k
        self.similarity_threshold = similarity_threshold
        self.cache = {}
        self.cache_size = cache_size
    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        video_id: Optional[int] = None,
        youtube_video_id: Optional[str] = None,
        document_id: Optional[int] = None,
        filename: Optional[str] = None,
        workspace_id: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        max_context_tokens: Optional[int] = None,
        use_cache: bool = True,
        user_id: Optional[int] = None,
        transcript_language: Optional[str] = None
    ) -> Dict[str, Any]:
        start_time = time.perf_counter()
        
        cache_key = self._get_cache_key_extended(query, video_id, youtube_video_id, document_id, filename, workspace_id, top_k)
        if use_cache and cache_key in self.cache:
            logger.debug(f"Cache hit for query: {query[:50]}")
            return self.cache[cache_key]
        
        # 1. Query Expansion (HyDE)
        expanded_query = query
        if self.use_query_expansion:
            try:
                expanded_query = self.hyde.generate_hypothetical_document(query)
            except Exception as e:
                logger.error(f"HyDE expansion failed: {e}")
        
        t0_embedding = time.perf_counter()
        # Generate embedding for dense retrieval
        from app.ml.embeddings.embedder import get_embedder
        embedder = get_embedder()
        query_vector = embedder.embed_text(expanded_query)
        embedding_ms = int((time.perf_counter() - t0_embedding) * 1000)
        
        t0_search = time.perf_counter()
        # 2. Setup Dense Filter Conditions & Search
        dense_results = []
        active_pdf_ids = []
        active_video_ids = []
        
        db = SessionLocal()
        try:
            pdf_filter = None
            yt_filter = None
            
            # Fetch workspace scope if requested
            if workspace_id:
                workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
                if workspace:
                    pdfs = db.query(PDFDocument).filter(PDFDocument.workspace_id == workspace_id).all()
                    videos = db.query(YouTubeVideo).filter(YouTubeVideo.workspace_id == workspace_id).all()
                    
                    active_pdf_ids = [p.id for p in pdfs]
                    active_video_ids = [v.id for v in videos]
                    
                    if pdfs:
                        pdf_filter = Filter(should=[FieldCondition(key="document_filename", match=MatchValue(value=str(pdf.filename))) for pdf in pdfs])
                    if videos:
                        yt_filter = Filter(should=[FieldCondition(key="youtube_video_id", match=MatchValue(value=str(video.video_id))) for video in videos])
            else:
                # Single document filters
                if document_id:
                    doc = db.query(PDFDocument).filter(PDFDocument.id == document_id).first()
                    if doc:
                        pdf_filter = Filter(must=[FieldCondition(key="document_filename", match=MatchValue(value=str(doc.filename)))])
                        active_pdf_ids = [doc.id]
                elif filename:
                    pdf_filter = Filter(must=[FieldCondition(key="document_filename", match=MatchValue(value=filename))])
                    doc = db.query(PDFDocument).filter(PDFDocument.filename == filename).first()
                    if doc:
                        active_pdf_ids = [doc.id]
                        
                # Single video filters
                if video_id:
                    video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
                    if video:
                        yt_filter = Filter(must=[FieldCondition(key="youtube_video_id", match=MatchValue(value=str(video.video_id)))])
                        active_video_ids = [video.id]
                elif youtube_video_id:
                    yt_filter = Filter(must=[FieldCondition(key="youtube_video_id", match=MatchValue(value=youtube_video_id))])
                    video = db.query(YouTubeVideo).filter(YouTubeVideo.video_id == youtube_video_id).first()
                    if video:
                        active_video_ids = [video.id]

            # Execute dense retrieval on Qdrant
            client = self.vector_store_pdf._get_client()
            threshold = similarity_threshold or self.similarity_threshold
            
            if pdf_filter or (workspace_id and active_pdf_ids) or active_pdf_ids:
                try:
                    raw_pdf = client.search(
                        collection_name=self.vector_store_pdf.collection_name,
                        query_vector=query_vector.tolist(),
                        query_filter=pdf_filter,
                        limit=50,
                        score_threshold=threshold
                    )
                    for res in raw_pdf:
                        dense_results.append({
                            "chunk_id": res.id,
                            "text": res.payload.get("text", "") if res.payload else "",
                            "score": res.score,
                            "similarity_score": res.score,
                            "chunk_index": res.payload.get("chunk_index", 0) if res.payload else 0,
                            "source_type": "pdf",
                            "metadata": res.payload
                        })
                except Exception as e:
                    logger.error(f"Dense PDF search failed: {e}")
                    
            if yt_filter or (workspace_id and active_video_ids) or active_video_ids:
                try:
                    raw_yt = client.search(
                        collection_name=self.vector_store_yt.collection_name,
                        query_vector=query_vector.tolist(),
                        query_filter=yt_filter,
                        limit=50,
                        score_threshold=threshold
                    )
                    for res in raw_yt:
                        dense_results.append({
                            "chunk_id": res.id,
                            "text": res.payload.get("text", "") if res.payload else "",
                            "score": res.score,
                            "similarity_score": res.score,
                            "chunk_index": res.payload.get("chunk_index", 0) if res.payload else 0,
                            "source_type": "youtube",
                            "start_time": res.payload.get("start_time", 0.0) if res.payload else 0.0,
                            "end_time": res.payload.get("end_time", 0.0) if res.payload else 0.0,
                            "duration": res.payload.get("duration", 0.0) if res.payload else 0.0,
                            "metadata": res.payload
                        })
                except Exception as e:
                    logger.error(f"Dense YouTube search failed: {e}")
                    
            # 3. Retrieve chunks from DB for in-memory BM25 lexical indexing
            all_db_chunks = []
            
            if active_pdf_ids:
                pdf_chunks = db.query(PDFChunk).filter(PDFChunk.document_id.in_(active_pdf_ids)).all()
                for chunk in pdf_chunks:
                    doc_filename = chunk.document.filename if chunk.document else ""
                    all_db_chunks.append({
                        "chunk_id": chunk.chunk_id or str(chunk.id),
                        "text": chunk.text,
                        "chunk_index": chunk.chunk_index or 0,
                        "source_type": "pdf",
                        "metadata": {
                            "document_filename": doc_filename,
                            "document_id": chunk.document_id
                        }
                    })
                    
            if active_video_ids:
                yt_chunks = db.query(YouTubeTranscriptChunk).filter(YouTubeTranscriptChunk.video_id.in_(active_video_ids)).all()
                for chunk in yt_chunks:
                    yt_video_id = chunk.video.video_id if chunk.video else ""
                    all_db_chunks.append({
                        "chunk_id": chunk.chunk_uid or str(chunk.id),
                        "text": chunk.text,
                        "chunk_index": chunk.chunk_index or 0,
                        "source_type": "youtube",
                        "start_time": chunk.start_time,
                        "end_time": chunk.end_time,
                        "duration": chunk.duration,
                        "metadata": {
                            "youtube_video_id": yt_video_id,
                            "video_id": chunk.video_id
                        }
                    })
                    
        finally:
            db.close()
            
        # 4. Lexical BM25 Sparse Search
        sparse_results = []
        if all_db_chunks:
            try:
                indexer = BM25Indexer()
                indexer.fit(all_db_chunks)
                sparse_results = indexer.search(query, top_k=50)
            except Exception as e:
                logger.error(f"BM25 sparse search failed: {e}")
                
        # 5. Reciprocal Rank Fusion (RRF)
        fused_results = []
        if dense_results or sparse_results:
            fused_results = reciprocal_rank_fusion(
                dense_results=dense_results,
                sparse_results=sparse_results,
                k=60,
                top_n=20
            )
            
        search_ms = int((time.perf_counter() - t0_search) * 1000)
        t0_rerank = time.perf_counter()
        
        # 6. Neural Cross-Encoder Reranking
        reranked_results = fused_results
        if self.use_reranking and fused_results:
            try:
                reranked_results = self.reranker.rerank(query, fused_results, top_n=10)
            except Exception as e:
                logger.error(f"Neural reranking failed: {e}")
                
        # 7. Context Compression
        compressed_results = reranked_results
        if reranked_results:
            try:
                compressed_results = self.compressor.compress(query, reranked_results)
            except Exception as e:
                logger.error(f"Context compression failed: {e}")
                
        rerank_ms = int((time.perf_counter() - t0_rerank) * 1000)
        
        # 8. Final Context Optimization (tokens capacity)
        limit_k = top_k or self.default_top_k
        if max_context_tokens:
            self.context_optimizer.max_tokens = max_context_tokens
            
        final_chunks = self.context_optimizer.optimize_context(
            chunks=compressed_results,
            query=query,
            max_tokens=max_context_tokens
        )
        
        retrieval_time = time.perf_counter() - start_time
        
        result = {
            "query": query,
            "expanded_query": expanded_query,
            "chunks": final_chunks[:limit_k],
            "total_chunks_retrieved": len(dense_results) + len(sparse_results),
            "chunks_used": len(final_chunks[:limit_k]),
            "retrieval_time": retrieval_time,
            "metadata": {
                "query_expansions": 1 if self.use_query_expansion else 0,
                "reranked": self.use_reranking,
                "compressed": True,
                "cache_hit": False,
                "latency": {
                    "embedding_ms": embedding_ms,
                    "search_ms": search_ms,
                    "rerank_ms": rerank_ms
                }
            }
        }
        
        if use_cache and result["chunks_used"] > 0:
            self._cache_result(cache_key, result)
            
        logger.info(
            f"RAG retrieval completed: {len(result['chunks'])} chunks in {retrieval_time:.3f}s"
        )
        
        return result

    def _get_cache_key_extended(
        self,
        query: str,
        video_id: Optional[int],
        youtube_video_id: Optional[str],
        document_id: Optional[int],
        filename: Optional[str],
        workspace_id: Optional[int],
        top_k: Optional[int]
    ) -> str:
        key_data = {
            "query": query.lower().strip(),
            "video_id": video_id,
            "youtube_video_id": youtube_video_id,
            "document_id": document_id,
            "filename": filename,
            "workspace_id": workspace_id,
            "top_k": top_k
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_cache_key(
        self,
        query: str,
        video_id: Optional[int],
        youtube_video_id: Optional[str],
        top_k: Optional[int]
    ) -> str:
        return self._get_cache_key_extended(query, video_id, youtube_video_id, None, None, None, top_k)
    
    def _cache_result(self, key: str, result: Dict[str, Any]):
        if len(self.cache) >= self.cache_size:
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        result["metadata"]["cache_hit"] = True
        self.cache[key] = result
    
    def clear_cache(self):
        self.cache.clear()
        logger.info("RAG cache cleared")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        return {
            "cache_size": len(self.cache),
            "max_cache_size": self.cache_size,
            "cache_usage": len(self.cache) / self.cache_size if self.cache_size > 0 else 0
        }


_rag_engine_instance: Optional[RAGRetrievalEngine] = None


def get_rag_engine(
    similarity_threshold: float = 0.6,
    default_top_k: int = 10,
    rerank_top_k: int = 5,
    use_query_expansion: bool = True,
    use_reranking: bool = True,
    use_diversity: bool = True
) -> RAGRetrievalEngine:
    global _rag_engine_instance
    
    if _rag_engine_instance is None:
        _rag_engine_instance = RAGRetrievalEngine(
            similarity_threshold=similarity_threshold,
            default_top_k=default_top_k,
            rerank_top_k=rerank_top_k,
            use_query_expansion=use_query_expansion,
            use_reranking=use_reranking,
            use_diversity=use_diversity
        )
    
    return _rag_engine_instance
