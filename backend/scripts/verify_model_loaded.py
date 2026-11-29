import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.ml.embeddings.embedder import get_embedder, clear_embedder_cache
from app.core.config import get_settings
from app.core.utils import get_logger

logger = get_logger(__name__)

def verify_model():
    print("=" * 80)
    print("VERIFYING EMBEDDING MODEL".center(80))
    print("=" * 80)
    
    settings = get_settings()
    print(f"\nConfig setting: {settings.embedding_model}")
    
    print("\nLoading embedder...")
    embedder = get_embedder()
    
    try:
        model_path = embedder.model._modules['0'].auto_model.config.name_or_path
        print(f"\n✓ Currently loaded model: {model_path}")
        
        expected = "paraphrase-multilingual-MiniLM-L12-v2"
        if expected in model_path:
            print(f"✓ Correct model loaded: {expected}")
        else:
            print(f"⚠️  Wrong model loaded! Expected: {expected}")
            print(f"\nSolution: Restart backend server to load new model")
            print("  OR run: python scripts/clear_embedder_cache.py")
            return False
        
        print(f"\n✓ Embedding dimension: {embedder.get_dimension()}")
        print(f"✓ Expected dimension: {settings.VECTOR_SIZE}")
        
        if embedder.get_dimension() == settings.VECTOR_SIZE:
            print("✓ Dimension matches config")
        else:
            print("⚠️  Dimension mismatch!")
            return False
        
        print("\n" + "=" * 80)
        print("MODEL VERIFICATION COMPLETE".center(80))
        print("=" * 80)
        print("\n✓ Model is correct and ready to use!")
        return True
        
    except Exception as e:
        print(f"\n❌ Error verifying model: {str(e)}")
        logger.error("Model verification failed", exc_info=True)
        return False


if __name__ == "__main__":
    success = verify_model()
    sys.exit(0 if success else 1)

