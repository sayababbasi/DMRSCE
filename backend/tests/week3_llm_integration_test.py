
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.llm.llama_runner import (
    get_llama_model,
    is_model_loaded,
    format_llama_prompt,
    generate_response
)
from app.ml.llm.qa_chain import get_qa_chain
from app.ml.llm.summarization_engine import get_summarization_engine
from app.ml.llm.prompt_templates import PromptTemplates
from app.core.utils import get_logger

logger = get_logger(__name__)


def test_model_loading():
    """Test if Llama-3 model loads correctly"""
    print("\n" + "=" * 60)
    print("Test 1: Model Loading")
    print("=" * 60)
    
    try:
        model = get_llama_model()
        if model:
            print("[OK] Model loaded successfully")
            print(f"  Model type: {type(model)}")
            return True
        else:
            print("[FAIL] Model loading failed")
            return False
    except Exception as e:
        print(f"[FAIL] Model loading error: {str(e)}")
        return False


def test_prompt_formatting():
    """Test prompt formatting"""
    print("\n" + "=" * 60)
    print("Test 2: Prompt Formatting")
    print("=" * 60)
    
    try:
        system_prompt = "You are a helpful assistant."
        user_message = "What is Python?"
        
        prompt = format_llama_prompt(
            system_prompt=system_prompt,
            user_message=user_message
        )
        
        if prompt and len(prompt) > 0:
            print("[OK] Prompt formatted successfully")
            print(f"  Prompt length: {len(prompt)} characters")
            print(f"  Contains system prompt: {'system' in prompt.lower()}")
            print(f"  Contains user message: {'python' in prompt.lower()}")
            return True
        else:
            print("[FAIL] Prompt formatting failed")
            return False
    except Exception as e:
        print(f"[FAIL] Prompt formatting error: {str(e)}")
        return False


def test_basic_generation():
    """Test basic text generation"""
    print("\n" + "=" * 60)
    print("Test 3: Basic Text Generation")
    print("=" * 60)
    
    if not is_model_loaded():
        print("⚠ Model not loaded, skipping generation test")
        return False
    
    try:
        prompt = format_llama_prompt(
            system_prompt="You are a helpful assistant.",
            user_message="Say 'Hello, World!' in one sentence."
        )
        
        response = generate_response(
            prompt=prompt,
            max_tokens=50,
            temperature=0.7
        )
        
        answer = response.get("text", "")
        tokens = response.get("tokens_generated", 0)
        
        if answer:
            print("[OK] Generation successful")
            print(f"  Response: {answer[:100]}...")
            print(f"  Tokens generated: {tokens}")
            return True
        else:
            print("[FAIL] Generation failed - no response")
            return False
    except Exception as e:
        print(f"[FAIL] Generation error: {str(e)}")
        return False


def test_qa_chain():
    """Test QA chain with sample context"""
    print("\n" + "=" * 60)
    print("Test 4: QA Chain")
    print("=" * 60)
    
    if not is_model_loaded():
        print("⚠ Model not loaded, skipping QA chain test")
        return False
    
    try:
        # Sample context chunks
        context_chunks = [
            {
                "text": "Python is a high-level programming language known for its simplicity and readability. It was created by Guido van Rossum and first released in 1991.",
                "start_time": 0.0,
                "end_time": 10.0,
                "similarity_score": 0.95,
                "video_id": 1,
                "youtube_video_id": "test123",
                "metadata": {"video_title": "Python Tutorial"}
            },
            {
                "text": "Python supports multiple programming paradigms including procedural, object-oriented, and functional programming.",
                "start_time": 10.0,
                "end_time": 20.0,
                "similarity_score": 0.88,
                "video_id": 1,
                "youtube_video_id": "test123",
                "metadata": {"video_title": "Python Tutorial"}
            }
        ]
        
        video_info = {
            "title": "Python Tutorial",
            "duration_seconds": 300,
            "video_id": 1
        }
        
        qa_chain = get_qa_chain()
        result = qa_chain.answer_question(
            question="What is Python?",
            context_chunks=context_chunks,
            video_info=video_info,
            include_sources=True
        )
        
        answer = result.get("answer", "")
        sources = result.get("sources", [])
        confidence = result.get("confidence", 0.0)
        
        if answer:
            print("[OK] QA chain successful")
            print(f"  Answer: {answer[:150]}...")
            print(f"  Confidence: {confidence:.2f}")
            print(f"  Sources: {len(sources)}")
            return True
        else:
            print("[FAIL] QA chain failed - no answer")
            return False
    except Exception as e:
        print(f"[FAIL] QA chain error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_summarization():
    """Test summarization engine"""
    print("\n" + "=" * 60)
    print("Test 5: Summarization Engine")
    print("=" * 60)
    
    if not is_model_loaded():
        print("⚠ Model not loaded, skipping summarization test")
        return False
    
    try:
        # Sample transcript
        transcript = """
        Python is a high-level programming language that was created by Guido van Rossum and first released in 1991.
        It is known for its simple syntax and readability, which makes it an excellent choice for beginners.
        Python supports multiple programming paradigms including procedural, object-oriented, and functional programming.
        It has a large standard library and an active community that contributes thousands of third-party packages.
        Python is widely used in web development, data science, artificial intelligence, automation, and many other fields.
        """
        
        video_info = {
            "title": "Introduction to Python",
            "duration_seconds": 300
        }
        
        summarization_engine = get_summarization_engine()
        result = summarization_engine.summarize_transcript(
            transcript_text=transcript,
            summary_type="medium",
            video_info=video_info
        )
        
        summary = result.get("summary", "")
        key_points = result.get("key_points", [])
        
        if summary:
            print("[OK] Summarization successful")
            print(f"  Summary: {summary[:200]}...")
            print(f"  Key points: {len(key_points)}")
            return True
        else:
            print("[FAIL] Summarization failed - no summary")
            return False
    except Exception as e:
        print(f"[FAIL] Summarization error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("Week 3: LLM Integration Tests")
    print("=" * 60)
    
    results = []
    
    # Test 1: Model loading
    results.append(("Model Loading", test_model_loading()))
    
    # Test 2: Prompt formatting (doesn't require model)
    results.append(("Prompt Formatting", test_prompt_formatting()))
    
    # Test 3: Basic generation (requires model)
    results.append(("Basic Generation", test_basic_generation()))
    
    # Test 4: QA chain (requires model)
    results.append(("QA Chain", test_qa_chain()))
    
    # Test 5: Summarization (requires model)
    results.append(("Summarization", test_summarization()))
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status}: {test_name}")
    
    print("=" * 60)
    print(f"Total: {passed}/{total} tests passed")
    print("=" * 60)
    
    return passed == total


if __name__ == "__main__":
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

