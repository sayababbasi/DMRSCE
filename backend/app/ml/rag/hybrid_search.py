import re
import hashlib
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi

class BM25Indexer:
    def __init__(self):
        self.bm25 = None
        self.chunks = []
        
    def _tokenize(self, text: str) -> List[str]:
        # Simple English tokenizer, stripping special characters and lowering case
        text = text.lower()
        return re.findall(r'\w+', text)
        
    def fit(self, chunks: List[Dict[str, Any]]):
        """Fits the BM25 model on a list of text chunks"""
        self.chunks = chunks
        if not chunks:
            return
        corpus = [self._tokenize(chunk.get("text", "")) for chunk in chunks]
        self.bm25 = BM25Okapi(corpus)
        
    def search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """Searches fitted chunks using BM25 and returns sorted results"""
        if not self.bm25 or not self.chunks:
            return []
        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        scored_chunks = []
        for idx, score in enumerate(scores):
            chunk_copy = self.chunks[idx].copy()
            chunk_copy["sparse_score"] = float(score)
            scored_chunks.append(chunk_copy)
            
        scored_chunks.sort(key=lambda x: x["sparse_score"], reverse=True)
        return scored_chunks[:top_k]


def reciprocal_rank_fusion(
    dense_results: List[Dict[str, Any]],
    sparse_results: List[Dict[str, Any]],
    k: int = 60,
    top_n: int = 20
) -> List[Dict[str, Any]]:
    """
    Applies Reciprocal Rank Fusion (RRF) to merge dense and sparse search results.
    RRF score formula: RRF_Score(d) = sum_{m in models} (1 / (k + rank_m(d)))
    """
    rrf_scores = {}
    chunk_map = {}
    
    def get_chunk_key(chunk: Dict[str, Any]) -> str:
        for key in ["chunk_id", "id", "chunk_uid"]:
            if key in chunk and chunk[key]:
                return str(chunk[key])
        return hashlib.md5(chunk.get("text", "").encode("utf-8")).hexdigest()

    # Process dense results
    for rank, chunk in enumerate(dense_results):
        key = get_chunk_key(chunk)
        if key not in chunk_map:
            chunk_map[key] = chunk.copy()
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (k + rank + 1))
        
    # Process sparse results
    for rank, chunk in enumerate(sparse_results):
        key = get_chunk_key(chunk)
        if key not in chunk_map:
            chunk_map[key] = chunk.copy()
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (k + rank + 1))
        
    merged_results = []
    for key, score in rrf_scores.items():
        chunk = chunk_map[key]
        chunk["rrf_score"] = score
        merged_results.append(chunk)
        
    merged_results.sort(key=lambda x: x["rrf_score"], reverse=True)
    return merged_results[:top_n]
