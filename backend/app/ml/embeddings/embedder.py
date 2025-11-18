from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Dict, Any, Optional, Callable
import gc
from app.core.utils import get_logger

logger = get_logger()


class Embedder:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        # Initialize embedding model
        try:
            logger.info(f"Loading embedding model: {model_name}")
            self.model = SentenceTransformer(model_name)
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded successfully. Embedding dimension: {self.dimension}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text string
            
        Returns:
            numpy array of embeddings
        """
        try:
            if not text or not text.strip():
                logger.warning("Empty text provided for embedding")
                return np.zeros(self.dimension)
            
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise
    
    def embed_batch(
        self, 
        texts: List[str], 
        batch_size: int = 32,
        show_progress: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for multiple texts (optimized batching)
        
        Args:
            texts: List of text strings
            batch_size: Number of texts to process at once
            show_progress: Whether to show progress bar
            
        Returns:
            numpy array of shape (n_texts, embedding_dim)
        """
        try:
            if not texts:
                logger.warning("Empty text list provided")
                return np.array([])
            
            logger.info(f"Embedding {len(texts)} texts in batches of {batch_size}")
            
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=show_progress
            )
            
            logger.info(f"Successfully embedded {len(texts)} texts")
            return embeddings
            
        except Exception as e:
            logger.error(f"Error in batch embedding: {str(e)}")
            raise
    
    def embed_chunks(
        self,
        chunks: List[Dict[str, Any]],
        batch_size: int = 32,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        memory_efficient: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate embeddings for transcript chunks with progress tracking and memory optimization.
        
        Args:
            chunks: List of chunk dictionaries with 'text' key
            batch_size: Number of chunks to process at once
            progress_callback: Optional callback function(current_processed, total)
            memory_efficient: Whether to use memory-efficient processing (clears cache between batches)
            
        Returns:
            List of chunks with 'embedding' key added (numpy array)
        """
        if not chunks:
            logger.warning("Empty chunk list provided")
            return []
        
        total_chunks = len(chunks)
        logger.info(f"Generating embeddings for {total_chunks} chunks (batch_size={batch_size})")
        
        texts = [chunk.get("text", "").strip() for chunk in chunks]
        
        if memory_efficient and total_chunks > batch_size:
            embeddings_list = []
            num_batches = (total_chunks + batch_size - 1) // batch_size
            
            for batch_idx in range(num_batches):
                start_idx = batch_idx * batch_size
                end_idx = min(start_idx + batch_size, total_chunks)
                batch_texts = texts[start_idx:end_idx]
                
                if progress_callback:
                    progress_callback(start_idx, total_chunks)
                
                batch_embeddings = self.model.encode(
                    batch_texts,
                    batch_size=min(batch_size, len(batch_texts)),
                    convert_to_numpy=True,
                    show_progress_bar=False
                )
                
                embeddings_list.append(batch_embeddings)
                
                if memory_efficient:
                    gc.collect()
            
            all_embeddings = np.vstack(embeddings_list)
        else:
            all_embeddings = self.embed_batch(texts, batch_size=batch_size, show_progress=False)
        
        if progress_callback:
            progress_callback(total_chunks, total_chunks)
        
        for idx, chunk in enumerate(chunks):
            chunk["embedding"] = all_embeddings[idx]
            chunk["embedding_dimension"] = self.dimension
        
        logger.info(f"Successfully generated embeddings for {total_chunks} chunks (dimension={self.dimension})")
        return chunks
    
    def get_dimension(self) -> int:
        """Return embedding dimension"""
        return self.dimension
    
    def calculate_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score between 0 and 1
        """
        try:
            # Cosine similarity
            similarity = np.dot(embedding1, embedding2) / (
                np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
            )
            return float(similarity)
        except Exception as e:
            logger.error(f"Error calculating similarity: {str(e)}")
            return 0.0


_embedder_instance = None

def get_embedder(model_name: str = "all-MiniLM-L6-v2") -> Embedder:
    """
    Get singleton instance of Embedder
    
    Args:
        model_name: Model to use (default: all-MiniLM-L6-v2)
    
    Returns:
        Embedder instance
    """
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = Embedder(model_name)
    return _embedder_instance


def generate_chunk_embeddings(
    chunks: List[Dict[str, Any]],
    model_name: str = "all-MiniLM-L6-v2",
    batch_size: int = 32,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    memory_efficient: bool = True
) -> List[Dict[str, Any]]:
    """
    Generate embeddings for transcript chunks.
    
    Args:
        chunks: List of chunk dictionaries with 'text' key
        model_name: Embedding model name (default: all-MiniLM-L6-v2)
        batch_size: Batch size for processing
        progress_callback: Optional progress callback
        memory_efficient: Use memory-efficient processing
        
    Returns:
        List of chunks with embeddings added
    """
    embedder = get_embedder(model_name)
    
    expected_dimension = 384
    if embedder.get_dimension() != expected_dimension:
        logger.warning(
            f"Embedding dimension mismatch: expected {expected_dimension}, "
            f"got {embedder.get_dimension()}"
        )
    
    return embedder.embed_chunks(
        chunks=chunks,
        batch_size=batch_size,
        progress_callback=progress_callback,
        memory_efficient=memory_efficient
    )