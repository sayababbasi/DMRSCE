import os
import sys
from pathlib import Path

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sentence_transformers import SentenceTransformer
from app.core.utils import get_logger

logger = get_logger(__name__)


def setup_multilingual_model():
    print("=" * 80)
    print("MULTILINGUAL EMBEDDING MODEL SETUP".center(80))
    print("=" * 80)
    
    model_name = "paraphrase-multilingual-MiniLM-L12-v2"
    full_model_name = f"sentence-transformers/{model_name}"
    
    print(f"\nModel: {full_model_name}")
    print("Size: ~215 MB")
    print("\nDownloading model (first time only)...")
    
    try:
        model = SentenceTransformer(full_model_name)
        
        print(f"\n✓ Model loaded successfully!")
        print(f"  Embedding dimension: {model.get_sentence_embedding_dimension()}")
        print(f"  Max sequence length: {model.max_seq_length}")
        
        # Test embedding
        test_text = "This is a test sentence."
        embedding = model.encode(test_text)
        print(f"\n✓ Test embedding generated:")
        print(f"  Input: '{test_text}'")
        print(f"  Embedding shape: {embedding.shape}")
        print(f"  Embedding dimension: {len(embedding)}")
        
        # Test with different languages
        test_texts = [
            "This is English text.",
            "یہ اردو متن ہے۔",
            "यह हिंदी पाठ है।",
            "Newton ka second law kya hota?"
        ]
        
        print(f"\n✓ Testing multilingual support:")
        embeddings = model.encode(test_texts)
        print(f"  Generated {len(embeddings)} embeddings")
        print(f"  Each embedding dimension: {len(embeddings[0])}")
        
        # Calculate similarity between English and Roman Urdu
        similarity = (embeddings[0] @ embeddings[3]) / (
            (embeddings[0] @ embeddings[0]) ** 0.5 * (embeddings[3] @ embeddings[3]) ** 0.5
        )
        print(f"\n✓ Cross-language similarity test:")
        print(f"  English vs Roman Urdu similarity: {similarity:.4f}")
        print(f"  (Higher = better cross-language matching)")
        
        print("\n" + "=" * 80)
        print("MODEL SETUP COMPLETE".center(80))
        print("=" * 80)
        print("\n✓ Model is ready to use!")
        print("✓ Multilingual support enabled")
        print("✓ All languages (English, Urdu, Hindi, Roman Urdu, etc.) supported")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error setting up model: {str(e)}")
        logger.error("Model setup failed", exc_info=True)
        return False


if __name__ == "__main__":
    success = setup_multilingual_model()
    sys.exit(0 if success else 1)

