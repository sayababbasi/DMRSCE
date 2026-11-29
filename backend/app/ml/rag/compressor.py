import re
from typing import List, Dict, Any
from app.ml.llm.llama_runner import generate_response, format_llama_prompt
from app.core.utils import get_logger

logger = get_logger(__name__)

class ContextCompressor:
    def __init__(self):
        pass
        
    def compress(self, query: str, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Compresses retrieved chunks by extracting only the sentences directly relevant to the query.
        To avoid slow execution on CPU, we group candidate chunks and ask the LLM to compress them in one pass.
        """
        if not chunks:
            return []
            
        logger.info(f"Compressing context for query: '{query[:50]}...' with {len(chunks)} candidate chunks.")
        
        # Build prompt grouping chunks
        context_str = ""
        for idx, chunk in enumerate(chunks):
            filename = chunk.get("metadata", {}).get("document_filename") or chunk.get("metadata", {}).get("filename") or "Doc"
            context_str += f"[Chunk {idx+1}] Source: {filename} (index {chunk.get('chunk_index', idx)})\nContent: {chunk.get('text', '')}\n\n"
            
        system_prompt = (
            "You are an AI context optimizer. Your job is to extract only the sentences and facts "
            "from the provided chunks that are directly relevant to answering the user's question. "
            "Follow these rules strictly:\n"
            "1. Output only the extracted relevant sentences, keeping their exact wording.\n"
            "2. Prepend each extracted segment with its source tag, e.g. '[Chunk X] exact text...'.\n"
            "3. Do not add any greeting, explanations, or summaries. Do not paraphrase.\n"
            "4. If a chunk contains no useful information, do not extract anything from it."
        )
        
        user_message = f"User Question: {query}\n\nRetrieved Chunks:\n{context_str}"
        prompt = format_llama_prompt(system_prompt=system_prompt, user_message=user_message)
        
        try:
            # Run LLM response with moderate context tokens
            result = generate_response(
                prompt=prompt,
                max_tokens=400,
                temperature=0.0  # Deterministic extraction
            )
            compressed_text = result.get("text", "").strip()
            
            if not compressed_text or "no useful information" in compressed_text.lower():
                logger.warning("Compression returned empty result or fallback, using raw chunks.")
                return chunks
                
            # Parse the compressed response back into pseudo-chunks
            compressed_chunks = []
            matches = list(re.finditer(r'\[Chunk (\d+)\]', compressed_text))
            
            if not matches:
                logger.warning("Could not parse compressed context structure, using original text as fallback.")
                return chunks
                
            for i, match in enumerate(matches):
                chunk_num = int(match.group(1)) - 1
                if chunk_num < 0 or chunk_num >= len(chunks):
                    continue
                    
                start_idx = match.end()
                end_idx = matches[i+1].start() if i + 1 < len(matches) else len(compressed_text)
                extracted_text = compressed_text[start_idx:end_idx].strip()
                
                if extracted_text and len(extracted_text) > 10:
                    compressed_chunk = chunks[chunk_num].copy()
                    compressed_chunk["text"] = extracted_text
                    compressed_chunk["is_compressed"] = True
                    compressed_chunks.append(compressed_chunk)
            
            if not compressed_chunks:
                logger.warning("No valid compressed fragments parsed, using original chunks.")
                return chunks
                
            logger.info(f"Successfully compressed {len(chunks)} chunks into {len(compressed_chunks)} optimized contexts.")
            return compressed_chunks
            
        except Exception as e:
            logger.error(f"Context compression failed: {e}. Falling back to raw chunks.")
            return chunks
