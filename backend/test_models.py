#!/usr/bin/env python3
"""
Model Verification Script
Tests all ML models required for D-MRSCE functionality
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_sentence_transformers():
    """Test if sentence-transformers is installed"""
    print("\n" + "="*60)
    print("1. Testing Sentence Transformers...")
    print("="*60)
    try:
        import sentence_transformers
        print(f"sentence-transformers installed: v{sentence_transformers.__version__}")
        return True
    except ImportError as e:
        print(f"sentence-transformers NOT installed: {e}")
        return False

def test_whisper():
    """Test if Whisper is installed"""
    print("\n" + "="*60)
    print("2. Testing Whisper...")
    print("="*60)
    try:
        import whisper
        version = whisper.__version__ if hasattr(whisper, '__version__') else 'Unknown'
        print(f"Whisper installed: {version}")
        return True
    except ImportError as e:
        print(f"Whisper NOT installed: {e}")
        return False

def test_llama_cpp():
    """Test if llama-cpp-python is installed"""
    print("\n" + "="*60)
    print("3. Testing llama-cpp-python...")
    print("="*60)
    try:
        from llama_cpp import Llama
        print(f"llama-cpp-python installed")
        return True
    except ImportError as e:
        print(f"llama-cpp-python NOT installed: {e}")
        return False

def test_llama_model():
    """Test if Llama model file exists"""
    print("\n" + "="*60)
    print("4. Testing Llama-3 Model File...")
    print("="*60)
    
    model_paths = [
        "/models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf",
        "./models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf",
        "../models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf",
    ]
    
    for path in model_paths:
        if os.path.exists(path):
            size_gb = os.path.getsize(path) / (1024**3)
            print(f" Llama-3 model found: {path}")
            print(f"   Size: {size_gb:.2f} GB")
            return True
    
    print(f" Llama-3 model NOT found in any of:")
    for path in model_paths:
        print(f"   - {path}")
    return False

def test_embeddings_model():
    """Test if embeddings model exists"""
    print("\n" + "="*60)
    print("5. Testing Embeddings Model...")
    print("="*60)
    
    model_paths = [
        "/models/embeddings/paraphrase-multilingual-MiniLM-L12-v2",
        "./models/embeddings/paraphrase-multilingual-MiniLM-L12-v2",
        "../models/embeddings/paraphrase-multilingual-MiniLM-L12-v2",
        "../models/reranker/ms-marco-MiniLM-L-6-v2"
    ]
    
    for path in model_paths:
        if os.path.exists(path) and os.path.isdir(path):
            files = os.listdir(path)
            print(f" Embeddings model found: {path}")
            print(f"   Files: {len(files)} files")
            return True
    
    print(f" Embeddings model NOT found in any of:")
    for path in model_paths:
        print(f"   - {path}")
    print("\nThis will cause PDF processing and Q&A to fail!")
    print("   The model will be downloaded on first use (if online)")
    return False

def test_whisper_model():
    """Test if Whisper model file exists"""
    print("\n" + "="*60)
    print("6. Testing Whisper Model File...")
    print("="*60)
    
    model_paths = [
        "/models/whisper/tiny.pt",
        "./models/whisper/tiny.pt",
        "../models/whisper/tiny.pt",
    ]
    
    for path in model_paths:
        if os.path.exists(path):
            size_mb = os.path.getsize(path) / (1024**2)
            print(f" Whisper model found: {path}")
            print(f"   Size: {size_mb:.2f} MB")
            return True
    
    print(f" Whisper model NOT found in any of:")
    for path in model_paths:
        print(f"   - {path}")
    return False

def test_gtts():
    """Test if gTTS is installed (fallback TTS)"""
    print("\n" + "="*60)
    print("7. Testing gTTS (Text-to-Speech Fallback)...")
    print("="*60)
    try:
        from gtts import gTTS
        print(" gTTS installed (TTS fallback available)")
        return True
    except ImportError as e:
        print(f" gTTS NOT installed: {e}")
        return False

def main():
    """Run all tests"""
    print("\n" + "#"*60)
    print("#  D-MRSCE Model Verification Script")
    print("#"*60)
    
    results = {}
    
    # Test all components
    results['sentence_transformers'] = test_sentence_transformers()
    results['whisper'] = test_whisper()
    results['llama_cpp'] = test_llama_cpp()
    results['llama_model'] = test_llama_model()
    results['embeddings_model'] = test_embeddings_model()
    results['whisper_model'] = test_whisper_model()
    results['gtts'] = test_gtts()
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print(f"\nTests Passed: {passed}/{total}")
    print("\nComponent Status:")
    for component, status in results.items():
        icon = "✅" if status else "❌"
        print(f"  {icon} {component}")
    
    # Critical issues
    print("\n" + "="*60)
    print("FUNCTIONALITY STATUS")
    print("="*60)
    
    if not results['embeddings_model']:
        print("\n PDF Processing & Q&A: WILL FAIL")
        print("   Reason: Embeddings model not found")
        print("   Solution: Model will download automatically on first PDF upload")
        print("   Expected download size: ~420MB")
    else:
        print("\n PDF Processing & Q&A: READY")
    
    if not results['llama_model']:
        print("\n Summarization: WILL FAIL")
        print("   Reason: Llama-3 model not found")
        print("   Solution: Download model manually")
    else:
        print("\n Summarization: READY")
    
    if not results['whisper_model']:
        print("\n⚠️  Speech Transcription: DEGRADED")
        print("   Reason: Whisper model not found")
        print("   Fallback: Will download on first use")
    else:
        print("\n Speech Transcription: READY")
    
    if not results['gtts']:
        print("\n Text-to-Speech: WILL FAIL")
        print("   Reason: gTTS not installed")
    else:
        print("\n Text-to-Speech: READY (using gTTS)")
    
    print("\n" + "#"*60)
    if passed == total:
        print("#  ALL MODELS READY - Full functionality available")
    elif results['llama_model'] and results['gtts']:
        print("#  PARTIAL FUNCTIONALITY - Some features may download models")
    else:
        print ("#  CRITICAL MODELS MISSING - Core features will NOT work")
    print("#"*60 + "\n")
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    exit(main())
