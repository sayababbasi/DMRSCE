from app.ml.llm.llama_runner import generate_response, format_llama_prompt
from app.core.utils import get_logger

logger = get_logger(__name__)

class HyDEGenerator:
    def __init__(self):
        pass
        
    def generate_hypothetical_document(self, query: str) -> str:
        """
        Generates a hypothetical document/paragraph that answers the query.
        This hypothetical document is then used for embedding-based dense retrieval.
        """
        logger.info(f"Generating HyDE hypothetical document for query: '{query[:50]}...'")
        
        system_prompt = (
            "You are an expert researcher. Given a user question, write a single highly technical paragraph "
            "that answers the question in detail. Write only the paragraph, with no conversational prefix, intro, or outro. "
            "Use exact technical terms, terminology, and patterns typical of academic papers or documentation."
        )
        
        user_message = f"Write a paragraph answering the question: '{query}'"
        
        prompt = format_llama_prompt(system_prompt=system_prompt, user_message=user_message)
        
        try:
            # We want deterministic output for HyDE, so set temperature = 0.2
            result = generate_response(
                prompt=prompt,
                max_tokens=256,
                temperature=0.2,
                top_p=0.9
            )
            hypothetical_doc = result.get("text", "").strip()
            
            logger.info(f"Successfully generated HyDE hypothetical document: {hypothetical_doc[:100]}...")
            return hypothetical_doc
        except Exception as e:
            logger.error(f"HyDE generation failed: {e}. Falling back to original query.")
            return query
