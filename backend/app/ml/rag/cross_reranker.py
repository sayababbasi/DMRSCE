import os
import torch
from sentence_transformers import CrossEncoder
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)

class NeuralReranker:
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        
        try:
            model_dir = settings.MODELS_DIR / "reranker"
            model_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract last folder/file name of repo
            model_folder_name = model_name.split("/")[-1]
            local_model_path = model_dir / model_folder_name
            
            if local_model_path.exists() and local_model_path.is_dir():
                logger.info(f"Loading local CrossEncoder from {local_model_path}")
                self.model = CrossEncoder(str(local_model_path), device=self.device)
            else:
                logger.info(f"Downloading CrossEncoder model {model_name}...")
                self.model = CrossEncoder(model_name, device=self.device, max_length=512)
                self.model.save(str(local_model_path))
                logger.info(f"CrossEncoder model saved locally to {local_model_path}")
                
        except Exception as e:
            logger.error(f"Failed to initialize CrossEncoder: {e}. Falling back to passthrough reranking.")

    def rerank(self, query: str, chunks: list[dict], top_n: int = 5) -> list[dict]:
        """
        Reranks a list of chunks based on a query using CrossEncoder.
        """
        if not self.model or not chunks:
            return chunks[:top_n]
            
        logger.info(f"Reranking {len(chunks)} chunks using CrossEncoder model...")
        
        # Prepare text pairs: [Query, Paragraph]
        pairs = [[query, chunk.get("text", "")] for chunk in chunks]
        
        try:
            scores = self.model.predict(pairs)
            
            scored_chunks = []
            for idx, score in enumerate(scores):
                chunk_copy = chunks[idx].copy()
                chunk_copy["rerank_score"] = float(score)
                chunk_copy["similarity_score"] = float(score)  # compatibility fallback
                scored_chunks.append(chunk_copy)
                
            scored_chunks.sort(key=lambda x: x["rerank_score"], reverse=True)
            logger.info(f"Successfully reranked chunks. Top score: {scored_chunks[0]['rerank_score'] if scored_chunks else 'N/A'}")
            return scored_chunks[:top_n]
            
        except Exception as e:
            logger.error(f"Error during reranking: {e}")
            return chunks[:top_n]
