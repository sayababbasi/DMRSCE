
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)


def check_model():
    """Check if model file exists and verify setup"""
    print("\n" + "=" * 60)
    print("Llama-3.1 Model Setup Verification")
    print("=" * 60)
    
    model_dir = settings.MODELS_DIR / "llama3"
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # Check for model files
    model_files = list(model_dir.glob("*.gguf"))
    
    if not model_files:
        print("\n❌ No model file found!")
        print(f"\nPlease place your model file in: {model_dir}")
        print("Expected file: Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
        return False
    
    print(f"\n✓ Found {len(model_files)} model file(s):")
    for model_file in model_files:
        size_gb = model_file.stat().st_size / (1024**3)
        print(f"  - {model_file.name} ({size_gb:.2f} GB)")
    
    # Check configured model
    configured_name = "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf"
    configured_path = model_dir / configured_name
    
    if configured_path.exists():
        print(f"\n✓ Configured model found: {configured_name}")
        size_gb = configured_path.stat().st_size / (1024**3)
        print(f"  Size: {size_gb:.2f} GB")
        print(f"  Path: {configured_path}")
        return True
    else:
        print(f"\n⚠ Configured model not found: {configured_name}")
        print(f"  But found: {model_files[0].name}")
        print(f"\nThe system will use: {model_files[0].name}")
        print("If you want to use a specific model, rename it to match the configured name.")
        return True


def main():
    """Main function"""
    try:
        success = check_model()
        
        if success:
            print("\n" + "=" * 60)
            print("Next Steps:")
            print("=" * 60)
            print("1. Test model loading:")
            print("   python tests/week3_llm_integration_test.py")
            print("\n2. Test with examples:")
            print("   python scripts/example_llm_usage.py")
            print("\n3. Start the API server:")
            print("   python main.py")
            print("\n4. Test API endpoints:")
            print("   POST /api/youtube/qa")
            print("   POST /api/youtube/summarize")
            print("=" * 60)
        else:
            print("\n" + "=" * 60)
            print("Setup incomplete. Please place the model file first.")
            print("=" * 60)
        
        return success
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(1)

