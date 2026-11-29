import logging
from typing import List, Any

from app.ml.llm.llama_runner import get_llama_model

logger = logging.getLogger(__name__)

class RAGEvaluator:
    """
    Evaluator engine to calculate standard RAG metrics:
    - Faithfulness
    - Answer Relevance
    - MRR (Mean Reciprocal Rank)
    """
    
    def __init__(self):
        self.llm = get_llama_model()
        
    def _parse_score(self, response: str, max_score: float = 1.0) -> float:
        """Helper to extract a score out of an LLM generation text."""
        try:
            words = response.replace("\n", " ").split()
            for w in words:
                try:
                    score = float(w.strip(",.;:[](){}"))
                    if 0 <= score <= 10:
                        if score > 1 and max_score == 1.0:
                            return score / 10.0
                        return score
                except ValueError:
                    continue
            return 0.0
        except Exception:
            return 0.0
            
    def evaluate_faithfulness(self, question: str, contexts: List[str], answer: str) -> float:
        """Checks if the answer is grounded in the provided contexts."""
        if not contexts or not answer:
            return 0.0
            
        combined_context = "\n---\n".join(contexts)
        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert evaluator. Given a context and an answer, evaluate if the answer is completely faithful to the context and does not hallucinate information. 
Output only a single number between 0.0 and 1.0 representing the faithfulness score. 1.0 means perfectly faithful.

Context:
{combined_context}
<|eot_id|><|start_header_id|>user<|end_header_id|>
Question: {question}
Answer: {answer}
Score:<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

        try:
            response: Any = self.llm(prompt, max_tokens=10, temperature=0.0)  # type: ignore
            text = response['choices'][0]['text'].strip()
            return self._parse_score(text)
        except Exception as e:
            logger.error(f"Error evaluating faithfulness: {e}")
            return 0.0

    def evaluate_answer_relevance(self, question: str, answer: str) -> float:
        """Checks how directly the answer addresses the question."""
        if not question or not answer:
            return 0.0
            
        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert evaluator. Evaluate how relevant and direct the following answer is to the given question.
Output only a single number between 0.0 and 1.0 representing the relevance score. 1.0 means perfectly relevant.

Question: {question}
<|eot_id|><|start_header_id|>user<|end_header_id|>
Answer: {answer}
Score:<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

        try:
            response: Any = self.llm(prompt, max_tokens=10, temperature=0.0)  # type: ignore
            text = response['choices'][0]['text'].strip()
            return self._parse_score(text)
        except Exception as e:
            logger.error(f"Error evaluating answer relevance: {e}")
            return 0.0

    def calculate_mrr(self, rank_of_first_relevant_chunk: int) -> float:
        """Calculate Mean Reciprocal Rank for a single query."""
        if rank_of_first_relevant_chunk <= 0:
            return 0.0
        return 1.0 / rank_of_first_relevant_chunk
