import sys
from pathlib import Path

# Add Parent Directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
env_path = Path(__file__).parent.parent.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)
    print(f"Loaded environment variables from: {env_path}")

from app.ml.rag.hyde import HyDEGenerator
from app.ml.rag.hybrid_search import BM25Indexer, reciprocal_rank_fusion
from app.ml.rag.cross_reranker import NeuralReranker
from app.ml.rag.compressor import ContextCompressor
from app.ml.rag.retrieval_engine import get_rag_engine
from app.ml.llm.qa_chain import get_qa_chain
from app.ml.llm.llama_runner import get_llama_model, is_model_loaded

def test_hyde():
    print("\n" + "=" * 60)
    print("Test 1: HyDE Generator")
    print("=" * 60)
    try:
        gen = HyDEGenerator()
        hypothetical = gen.generate_hypothetical_document("What is convolutional neural network?")
        print(f"[OK] HyDE generated successfully:\n{hypothetical[:150]}...")
        return True
    except Exception as e:
        print(f"[FAIL] HyDE test failed: {e}")
        return False

def test_bm25_rrf():
    print("\n" + "=" * 60)
    print("Test 2: BM25 & RRF Merging")
    print("=" * 60)
    try:
        chunks = [
            {"chunk_id": "c1", "text": "ResNet uses skip connections to avoid gradient vanishing problems.", "chunk_index": 0},
            {"chunk_id": "c2", "text": "Transformers rely entirely on attention mechanisms, dispensing with recurrence.", "chunk_index": 1},
            {"chunk_id": "c3", "text": "Self-attention calculations allow parallel training in Transformer networks.", "chunk_index": 2}
        ]
        indexer = BM25Indexer()
        indexer.fit(chunks)
        results = indexer.search("Transformer attention", top_k=2)
        print(f"[OK] BM25 Search found {len(results)} matches.")
        for r in results:
            print(f"  - Chunk {r['chunk_id']} (BM25 Score: {r['sparse_score']:.2f}): {r['text']}")
            
        dense_results = [
            {"chunk_id": "c3", "text": "Self-attention calculations allow parallel training in Transformer networks.", "score": 0.9},
            {"chunk_id": "c2", "text": "Transformers rely entirely on attention mechanisms, dispensing with recurrence.", "score": 0.8}
        ]
        fused = reciprocal_rank_fusion(dense_results, results, k=60, top_n=2)
        print(f"[OK] RRF completed successfully: merged count = {len(fused)}")
        for i, f in enumerate(fused):
            print(f"  - Rank {i+1}: Chunk {f['chunk_id']} (RRF score: {f['rrf_score']:.4f})")
        return True
    except Exception as e:
        print(f"[FAIL] BM25/RRF test failed: {e}")
        return False

def test_reranker():
    print("\n" + "=" * 60)
    print("Test 3: Cross-Encoder Neural Reranker")
    print("=" * 60)
    try:
        reranker = NeuralReranker()
        if not reranker.model:
            print("[FAIL] CrossEncoder model loading failed.")
            return False
            
        chunks = [
            {"chunk_id": "c1", "text": "A carrot is a root vegetable, usually orange in color.", "similarity_score": 0.5},
            {"chunk_id": "c2", "text": "Gradient descent is an optimization algorithm used to minimize loss functions in ML models.", "similarity_score": 0.5}
        ]
        
        reranked = reranker.rerank("How do you train machine learning models?", chunks, top_n=2)
        print("[OK] Neural reranking successful:")
        for r in reranked:
            print(f"  - Chunk {r['chunk_id']} (Score: {r['rerank_score']:.4f}): {r['text']}")
        if reranked[0]["chunk_id"] == "c2":
            print("[PASS] Correct chunk ranked first!")
            return True
        else:
            print("[FAIL] Incorrect chunk ranked first!")
            return False
    except Exception as e:
        print(f"[FAIL] Reranker test failed: {e}")
        return False

def test_compressor():
    print("\n" + "=" * 60)
    print("Test 4: Context Compressor")
    print("=" * 60)
    try:
        compressor = ContextCompressor()
        chunks = [
            {"chunk_id": "c1", "text": "Llama-3 is Meta's open weights model series. It is trained on 15T tokens and has an 8K context size. It comes in 8B and 70B parameter versions.", "chunk_index": 0}
        ]
        compressed = compressor.compress("What versions of Llama-3 were released?", chunks)
        print("[OK] Context compression completed successfully:")
        for c in compressed:
            print(f"  - Original: {chunks[0]['text']}")
            print(f"  - Compressed: {c['text']}")
        return True
    except Exception as e:
        print(f"[FAIL] Compressor test failed: {e}")
        return False

def test_citations():
    print("\n" + "=" * 60)
    print("Test 5: Citation-Aware QA Chain")
    print("=" * 60)
    try:
        qa_chain = get_qa_chain()
        context_chunks = [
            {
                "text": "The skip connections in ResNet pass inputs directly to output addition nodes, which avoids vanishing gradients.",
                "similarity_score": 0.95,
                "start_time": 0.0,
                "end_time": 10.0,
                "metadata": {"document_filename": "ResNet_Paper.pdf", "page": 4}
            },
            {
                "text": "SGD stands for Stochastic Gradient Descent, a simple optimizer.",
                "similarity_score": 0.8,
                "start_time": 10.0,
                "end_time": 20.0,
                "metadata": {"document_filename": "Optimizer_Doc.pdf", "page": 1}
            }
        ]
        
        result = qa_chain.answer_question(
            question="How does ResNet avoid gradient problems?",
            context_chunks=context_chunks,
            combine_chunks=False,
            context_type="pdf"
        )
        
        print(f"[OK] QA Chain Response:\n{result['answer']}")
        print("\n[OK] Citations returned:")
        for cite in result.get("sources", []):
            print(f"  - [{cite.get('citation_index')}] {cite.get('source_name')} ({cite.get('source_detail')}): {cite.get('text_preview')}")
            
        if result.get("sources"):
            print("[PASS] Citations correctly generated and returned.")
            return True
        else:
            print("[FAIL] Citations list is empty.")
            return False
    except Exception as e:
        print(f"[FAIL] Citations test failed: {e}")
        return False

def run_all_tests():
    print("\n" + "=" * 60)
    print("Phase 1 Advanced RAG Verification Tests")
    print("=" * 60)
    
    # Load model first
    get_llama_model()
    
    results = []
    results.append(("HyDE Generator", test_hyde()))
    results.append(("BM25 & RRF Merging", test_bm25_rrf()))
    results.append(("Neural Reranker", test_reranker()))
    results.append(("Context Compressor", test_compressor()))
    results.append(("Citations QA Chain", test_citations()))
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(1 for _, r in results if r)
    total = len(results)
    for name, r in results:
        status = "[PASS]" if r else "[FAIL]"
        print(f"{status}: {name}")
    print("=" * 60)
    print(f"Result: {passed}/{total} passed.")
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
