from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Dict, Any, Optional, Callable
import gc
from app.core.utils import get_logger
from app.core.config import get_settings

logger = get_logger()
settings = get_settings()


class Embedder:
    def __init__(self, model_name: Optional[str] = None):
        try:
            if model_name is None:
                model_name = settings.embedding_model
            
            # Clean up memory before loading model
            logger.info("Cleaning up memory before loading embedding model...")
            gc.collect()
            
            # Check for local model first (for deployment)
            local_model_path = settings.MODELS_DIR / "embeddings" / "paraphrase-multilingual-MiniLM-L12-v2"
            if local_model_path.exists() and local_model_path.is_dir():
                logger.info(f"Loading embedding model from local path: {local_model_path}")
                # Use device='cpu' and low_memory options for memory efficiency
                try:
                    self.model = SentenceTransformer(
                        str(local_model_path),
                        device='cpu',
                        model_kwargs={'low_cpu_mem_usage': True}
                    )
                    logger.info("Model loaded from local directory (deployment mode)")
                except Exception as e1:
                    logger.warning(f"Failed with low_memory option: {e1}, trying without...")
                    # Fallback: try without low_memory option
                    self.model = SentenceTransformer(str(local_model_path), device='cpu')
                    logger.info("Model loaded from local directory (fallback mode)")
            else:
                logger.info(f"Loading embedding model from cache: {model_name}")
                try:
                    self.model = SentenceTransformer(
                        model_name,
                        device='cpu',
                        model_kwargs={'low_cpu_mem_usage': True}
                    )
                    logger.info("Model loaded from HuggingFace cache")
                except Exception as e1:
                    logger.warning(f"Failed with low_memory option: {e1}, trying without...")
                    self.model = SentenceTransformer(model_name, device='cpu')
                    logger.info("Model loaded from HuggingFace cache (fallback mode)")
            
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded successfully. Embedding dimension: {self.dimension}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}", exc_info=True)
            # Clean up on error
            gc.collect()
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

        try:
            similarity = np.dot(embedding1, embedding2) / (
                np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
            )
            return float(similarity)
        except Exception as e:
            logger.error(f"Error calculating similarity: {str(e)}")
            return 0.0


_embedder_instance = None

def get_embedder(model_name: Optional[str] = None) -> Embedder:
    global _embedder_instance
    
    if _embedder_instance is None:
        _embedder_instance = Embedder(model_name)
    
    return _embedder_instance

def clear_embedder_cache():
    """Clear the cached embedder instance to force reload"""
    global _embedder_instance
    _embedder_instance = None
    logger.info("Embedder cache cleared")


def generate_chunk_embeddings(
    chunks: List[Dict[str, Any]],
    model_name: Optional[str] = None,
    batch_size: int = 32,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    memory_efficient: bool = True
) -> List[Dict[str, Any]]:

    embedder = get_embedder(model_name)
    
    actual_dimension = embedder.get_dimension()
    expected_dimension = settings.VECTOR_SIZE
    
    if actual_dimension != expected_dimension:
        logger.warning(
            f"Embedding dimension mismatch: expected {expected_dimension}, "
            f"got {actual_dimension}. Update VECTOR_SIZE in config."
        )
    
    return embedder.embed_chunks(
        chunks=chunks,
        batch_size=batch_size,
        progress_callback=progress_callback,
        memory_efficient=memory_efficient
    )