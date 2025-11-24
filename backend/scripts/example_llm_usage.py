
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.llm.llama_runner import get_llama_model
from app.ml.llm.qa_chain import get_qa_chain
from app.ml.llm.summarization_engine import get_summarization_engine
from app.core.utils import get_logger

logger = get_logger(__name__)


def example_qa():
    """Example: Question-Answering with context"""
    print("\n" + "=" * 60)
    print("Example: Question-Answering")
    print("=" * 60)
    
    # Sample context chunks (normally retrieved from vector DB)
    context_chunks = [
        {
            "text": "Python is a high-level programming language created by Guido van Rossum. It emphasizes code readability and simplicity.",
            "start_time": 0.0,
            "end_time": 15.0,
            "similarity_score": 0.95,
            "video_id": 1,
            "youtube_video_id": "example123",
            "metadata": {"video_title": "Python Tutorial"}
        },
        {
            "text": "Python supports multiple programming paradigms including object-oriented, functional, and procedural programming.",
            "start_time": 15.0,
            "end_time": 30.0,
            "similarity_score": 0.88,
            "video_id": 1,
            "youtube_video_id": "example123",
            "metadata": {"video_title": "Python Tutorial"}
        }
    ]
    
    video_info = {
        "title": "Introduction to Python Programming",
        "duration_seconds": 600,
        "video_id": 1,
        "youtube_video_id": "example123"
    }
    
    # Get QA chain
    qa_chain = get_qa_chain()
    
    # Ask question
    question = "What is Python and what programming paradigms does it support?"
    
    print(f"\nQuestion: {question}")
    print("\nGenerating answer...")
    
    result = qa_chain.answer_question(
        question=question,
        context_chunks=context_chunks,
        video_info=video_info,
        include_sources=True
    )
    
    print(f"\nAnswer: {result['answer']}")
    print(f"\nConfidence: {result['confidence']:.2f}")
    print(f"Tokens used: {result['tokens_used']}")
    print(f"\nSources:")
    for i, source in enumerate(result['sources'], 1):
        print(f"  {i}. {source['timestamp']} (relevance: {source['similarity_score']:.2f})")
        print(f"     Preview: {source['text_preview'][:80]}...")


def example_summarization():
    """Example: Video Summarization"""
    print("\n" + "=" * 60)
    print("Example: Video Summarization")
    print("=" * 60)
    
    # Sample transcript (normally from database)
    transcript = """
    Welcome to this Python programming tutorial. In this video, we'll cover the basics of Python programming.
    
    Python is a high-level programming language that was created by Guido van Rossum and first released in 1991.
    It is known for its simple syntax and readability, which makes it an excellent choice for beginners.
    
    Python supports multiple programming paradigms including procedural, object-oriented, and functional programming.
    This flexibility allows developers to choose the best approach for their specific problem.
    
    One of Python's greatest strengths is its extensive standard library. It includes modules for file I/O,
    networking, web development, data processing, and much more. This means you can accomplish a lot without
    installing additional packages.
    
    Python also has a vibrant ecosystem of third-party packages. The Python Package Index (PyPI) contains
    thousands of packages for various purposes, from web frameworks like Django and Flask to data science
    libraries like NumPy and Pandas.
    
    Python is widely used in many fields including web development, data science, artificial intelligence,
    automation, scientific computing, and education. Its versatility and ease of use make it a popular
    choice for both beginners and experienced developers.
    
    In the next section, we'll dive into Python syntax and learn how to write your first Python program.
    We'll cover variables, data types, control structures, and functions.
    """
    
    video_info = {
        "title": "Introduction to Python Programming",
        "duration_seconds": 600
    }
    
    # Get summarization engine
    summarization_engine = get_summarization_engine()
    
    print("\nGenerating medium summary...")
    
    result = summarization_engine.summarize_transcript(
        transcript_text=transcript,
        summary_type="medium",
        video_info=video_info
    )
    
    print(f"\nSummary:\n{result['summary']}")
    print(f"\nKey Points ({result['key_points_count']}):")
    for i, point in enumerate(result['key_points'], 1):
        print(f"  {i}. {point}")
    print(f"\nTokens used: {result['tokens_used']}")


def example_section_summarization():
    """Example: Section-based Summarization"""
    print("\n" + "=" * 60)
    print("Example: Section-based Summarization")
    print("=" * 60)
    
    # Sample sections (normally from chunked transcript)
    sections = [
        {
            "text": "Python is a high-level programming language created by Guido van Rossum. It emphasizes code readability and simplicity.",
            "start_time": 0.0,
            "end_time": 60.0,
            "chunk_index": 1
        },
        {
            "text": "Python supports multiple programming paradigms including object-oriented, functional, and procedural programming.",
            "start_time": 60.0,
            "end_time": 120.0,
            "chunk_index": 2
        },
        {
            "text": "Python has an extensive standard library and a vibrant ecosystem of third-party packages available through PyPI.",
            "start_time": 120.0,
            "end_time": 180.0,
            "chunk_index": 3
        }
    ]
    
    video_info = {
        "title": "Introduction to Python Programming"
    }
    
    # Get summarization engine
    summarization_engine = get_summarization_engine()
    
    print("\nGenerating section-based summary...")
    
    result = summarization_engine.summarize_by_sections(
        sections=sections,
        video_info=video_info
    )
    
    print(f"\nOverall Summary:\n{result['summary']}")
    print(f"\nSection Summaries ({len(result['sections'])}):")
    for section in result['sections']:
        print(f"\n  Section {section['section_index']} ({section['start_time']:.0f}s - {section['end_time']:.0f}s):")
        print(f"    {section['summary'][:150]}...")


def main():
    """Run all examples"""
    print("\n" + "=" * 60)
    print("Llama-3.1 Usage Examples")
    print("=" * 60)
    
    # Load model first (this will load it if not already loaded)
    print("\nLoading Llama-3.1 model...")
    try:
        model = get_llama_model()
        if model is None:
            print("\n❌ Failed to load model!")
            print("\nPlease ensure model file exists at:")
            print("  models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
            return
        print("✓ Model loaded successfully")
    except Exception as e:
        print(f"\n❌ Error loading model: {str(e)}")
        print("\nPlease check:")
        print("  1. Model file exists in models/llama3/")
        print("  2. File name: Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
        print("  3. Run: python scripts/setup_model.py to verify")
        return
    
    try:
        # Example 1: QA
        example_qa()
        
        # Example 2: Summarization
        example_summarization()
        
        # Example 3: Section-based summarization
        example_section_summarization()
        
        print("\n" + "=" * 60)
        print("Examples completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(1)

