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
                position_bonus * 0.1 +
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
        self.retrieval_service = RetrievalService(
            similarity_threshold=similarity_threshold,
            default_top_k=default_top_k * 2
        )
        self.query_processor = QueryProcessor()
        self.reranker = Reranker()
        self.context_optimizer = ContextOptimizer()
        
        self.use_query_expansion = use_query_expansion
        self.use_reranking = use_reranking
        self.use_diversity = use_diversity
        self.rerank_top_k = rerank_top_k
        self.cache = {}
        self.cache_size = cache_size
    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        video_id: Optional[int] = None,
        youtube_video_id: Optional[str] = None,
        similarity_threshold: Optional[float] = None,
        max_context_tokens: Optional[int] = None,
        use_cache: bool = True,
        user_id: Optional[int] = None,
        transcript_language: Optional[str] = None
    ) -> Dict[str, Any]:
        start_time = time.time()
        
        cache_key = self._get_cache_key(query, video_id, youtube_video_id, top_k)
        if use_cache and cache_key in self.cache:
            logger.debug(f"Cache hit for query: {query[:50]}")
            return self.cache[cache_key]
        
        query_info = self.query_processor.preprocess_query(query)
        logger.info(f"Query processed: intent={query_info['intent']}, type={query_info['query_type']}")
        
        queries = [query]
        if self.use_query_expansion:
            expansions = self.query_processor.expand_query(query)
            queries.extend(expansions[1:])
            logger.debug(f"Query expanded to {len(queries)} variants")
        
        all_results = []
        seen_chunk_ids = set()
        
        for q in queries:
            results = self.retrieval_service.search(
                query=q,
                top_k=top_k or self.retrieval_service.default_top_k,
                similarity_threshold=similarity_threshold,
                video_id=video_id,
                youtube_video_id=youtube_video_id,
                user_id=user_id,
                transcript_language=transcript_language
            )
            
            for result in results:
                chunk_id = result.get("chunk_id")
                if chunk_id and chunk_id not in seen_chunk_ids:
                    all_results.append(result)
                    seen_chunk_ids.add(chunk_id)
        
        logger.info(f"Retrieved {len(all_results)} unique chunks from {len(queries)} queries")
        
        # Apply strict similarity threshold filtering before reranking
        if similarity_threshold is not None and similarity_threshold > 0:
            initial_count = len(all_results)
            all_results = [
                r for r in all_results 
                if r.get("similarity_score", 0.0) >= similarity_threshold
            ]
            if initial_count > len(all_results):
                logger.info(
                    f"Filtered {initial_count - len(all_results)} chunks below similarity threshold {similarity_threshold}. "
                    f"Keeping {len(all_results)} chunks above threshold."
                )
        
        if self.use_reranking and all_results:
            all_results = self.reranker.rerank(
                query=query,
                results=all_results,
                top_k=self.rerank_top_k * 2,
                diversity_weight=0.1 if self.use_diversity else 0.0
            )
            logger.info(f"Reranked to {len(all_results)} chunks")
        
        if max_context_tokens:
            self.context_optimizer.max_tokens = max_context_tokens
        
        optimized_chunks = self.context_optimizer.optimize_context(
            chunks=all_results,
            query=query,
            max_tokens=max_context_tokens
        )
        
        retrieval_time = time.time() - start_time
        
        result = {
            "query": query,
            "query_info": query_info,
            "chunks": optimized_chunks,
            "total_chunks_retrieved": len(all_results),
            "chunks_used": len(optimized_chunks),
            "retrieval_time": retrieval_time,
            "metadata": {
                "query_expansions": len(queries) - 1,
                "reranked": self.use_reranking,
                "diversity_applied": self.use_diversity,
                "cache_hit": False
            }
        }
        
        if use_cache:
            self._cache_result(cache_key, result)
        
        logger.info(
            f"RAG retrieval completed: {len(optimized_chunks)} chunks in {retrieval_time:.3f}s"
        )
        
        return result
    
    def _get_cache_key(
        self,
        query: str,
        video_id: Optional[int],
        youtube_video_id: Optional[str],
        top_k: Optional[int]
    ) -> str:
        key_data = {
            "query": query.lower().strip(),
            "video_id": video_id,
            "youtube_video_id": youtube_video_id,
            "top_k": top_k
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_str.encode()).hexdigest()
    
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
