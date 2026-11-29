import json
import logging
from typing import List, Dict, Any, Optional
from app.ml.llm.llama_runner import generate_response, get_llama_model, format_llama_prompt

logger = logging.getLogger(__name__)

class QueryAgent:
    """
    Agent responsible for analyzing the user query and chat history to determine intent
    and formulate a standalone query for the vector database.
    """
    
    SYSTEM_PROMPT = """You are an intelligent query routing agent for a Chat Engine.
The user is asking a question about a specific document (PDF or YouTube transcript), or engaging in casual conversation, or asking a general knowledge question.

Your task is to analyze the user's latest query and the recent chat history, and output a JSON object with two fields:
1. "intent": One of "conversational", "document_qa", or "general_knowledge".
   - Use "conversational" if the user is just saying greeting, thanking, or chatting without asking a factual question (e.g., "hi", "how are you", "thanks").
   - Use "document_qa" if the user is asking about the content of the video/document, summarizing it, or asking a follow-up question related to it.
   - Use "general_knowledge" ONLY if the question is completely unrelated to any document or video and asks for general facts (e.g., "what is the capital of France?"). When in doubt, prefer "document_qa".
2. "standalone_query": If the intent is "document_qa", rewrite the latest query into a standalone, comprehensive search query that contains all necessary context from the chat history. For example, if the history talks about "Artificial Intelligence" and the user asks "What are its applications?", the standalone query should be "What are the applications of Artificial Intelligence?". If the query is already standalone, just return it. If the intent is not "document_qa", just return the original query.

You MUST respond ONLY with a valid JSON object. No other text.
Example:
{
  "intent": "document_qa",
  "standalone_query": "What are the applications of Artificial Intelligence?"
}
"""

    def __init__(self):
        if not get_llama_model():
            logger.warning("Llama model not loaded in QueryAgent. Will load on first use.")

    def process_query(self, query: str, chat_history: Optional[List[Dict[str, str]]] = None) -> Dict[str, str]:
        """
        Process the query and history to get intent and standalone query.
        """
        if not query or not query.strip():
            return {"intent": "conversational", "standalone_query": ""}
            
        history_text = ""
        if chat_history and len(chat_history) > 0:
            history_text = "Recent Chat History:\n"
            for msg in chat_history[-4:]: # Use last 4 messages for context
                role = "User" if msg.get("role") == "user" else "Assistant"
                content = msg.get("content", "")
                history_text += f"{role}: {content}\n"
                
        user_message = f"{history_text}\nLatest User Query: {query}\n\nAnalyze the query and history, and output the JSON object."
        
        prompt = format_llama_prompt(self.SYSTEM_PROMPT, user_message)
        
        try:
            logger.info(f"QueryAgent processing query: '{query[:50]}...'")
            response = generate_response(prompt, max_tokens=150, temperature=0.1)
            text = response.get("text", "").strip()
            
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
                
            start_idx = text.find("{")
            end_idx = text.rfind("}")
            if start_idx != -1 and end_idx != -1:
                json_str = text[start_idx:end_idx+1]
                result = json.loads(json_str)
                
                intent = result.get("intent", "document_qa")
                standalone = result.get("standalone_query", query)
                
                if intent not in ["conversational", "document_qa", "general_knowledge"]:
                    intent = "document_qa"
                    
                logger.info(f"QueryAgent Result: Intent='{intent}', Standalone='{standalone[:50]}'")
                return {"intent": intent, "standalone_query": standalone}
                
        except Exception as e:
            logger.error(f"Error in QueryAgent: {e}")
            
        return {"intent": "document_qa", "standalone_query": query}

_query_agent_instance = None

def get_query_agent() -> QueryAgent:
    global _query_agent_instance
    if _query_agent_instance is None:
        _query_agent_instance = QueryAgent()
    return _query_agent_instance
