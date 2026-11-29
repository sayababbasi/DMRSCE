import sys
from pathlib import Path

# Add Parent Directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
env_path = Path(__file__).parent.parent.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)
    print(f"Loaded environment variables from: {env_path}")

from app.ml.rag.evaluator import RAGEvaluator
from app.ml.llm.llama_runner import get_llama_model

def test_evaluator():
    print("\n" + "=" * 60)
    print("Test 1: RAG Evaluator Metrics")
    print("=" * 60)
    
    # Pre-load model
    get_llama_model()
    
    evaluator = RAGEvaluator()
    
    question = "What is the primary function of skip connections in ResNet?"
    context = [
        "ResNet introduces skip connections which bypass some layers in the neural network.",
        "The primary function of skip connections is to allow gradients to flow directly through the network, preventing the vanishing gradient problem during training."
    ]
    answer = "The primary function of skip connections in ResNet is to prevent the vanishing gradient problem by allowing gradients to flow directly through the network."
    bad_answer = "Skip connections are used to make the neural network look more like a human brain."
    
    print("Evaluating Faithfulness (Good Answer)...")
    f_score = evaluator.evaluate_faithfulness(question, context, answer)
    print(f"Faithfulness Score: {f_score}")
    
    print("Evaluating Faithfulness (Bad Answer)...")
    f_score_bad = evaluator.evaluate_faithfulness(question, context, bad_answer)
    print(f"Faithfulness Score (Bad): {f_score_bad}")
    
    print("Evaluating Answer Relevance (Good Answer)...")
    r_score = evaluator.evaluate_answer_relevance(question, answer)
    print(f"Relevance Score: {r_score}")
    
    print("Evaluating Answer Relevance (Bad Answer)...")
    r_score_bad = evaluator.evaluate_answer_relevance(question, bad_answer)
    print(f"Relevance Score (Bad): {r_score_bad}")
    
    print("Evaluating MRR...")
    mrr_score = evaluator.calculate_mrr(1) # Rank 1
    print(f"MRR for rank 1: {mrr_score}")
    
    if f_score >= 0.5 and f_score_bad < 0.5 and r_score >= 0.5:
        print("[PASS] Evaluator is working properly.")
        return True
    else:
        print("[FAIL] Evaluator results seem incorrect.")
        return False

if __name__ == "__main__":
    success = test_evaluator()
    sys.exit(0 if success else 1)
