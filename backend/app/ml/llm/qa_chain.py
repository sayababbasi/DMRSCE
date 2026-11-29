
from typing import List, Dict, Any, Optional
from app.ml.llm.llama_runner import (
    get_llama_model,
    format_llama_prompt,
    generate_response,
    truncate_context,
    estimate_tokens
)
from app.ml.llm.prompt_templates import PromptTemplates
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)


class QAChain:
    
    def __init__(
        self,
        max_context_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ):
        self.max_context_tokens = max_context_tokens or settings.LLM_MAX_CONTEXT_TOKENS
        self.temperature = temperature or settings.LLM_TEMPERATURE
        self.max_tokens = max_tokens or settings.LLM_MAX_TOKENS
        
        # Verify model is loaded
        if not get_llama_model():
            logger.warning("Llama-3 model not loaded. Will attempt to load on first use.")
    
    def _format_context_chunks(
        self,
        chunks: List[Dict[str, Any]],
        max_tokens: int
    ) -> List[Dict[str, Any]]:

        if not chunks:
            return []
        
        # Sort by similarity score (descending)
        sorted_chunks = sorted(
            chunks,
            key=lambda x: x.get("similarity_score", 0.0),
            reverse=True
        )
        
        # Select chunks that fit within token limit
        selected_chunks = []
        total_tokens = 0
        
        for chunk in sorted_chunks:
            chunk_text = chunk.get("text", "").strip()
            chunk_tokens = estimate_tokens(chunk_text)
            
            if total_tokens + chunk_tokens <= max_tokens:
                selected_chunks.append(chunk)
                total_tokens += chunk_tokens
            else:
                # Try to fit partial chunk if there's space
                remaining_tokens = max_tokens - total_tokens
                if remaining_tokens > 100:  # Only if significant space remains
                    # Truncate chunk text
                    truncated_text = truncate_context(chunk_text, remaining_tokens)
                    chunk_copy = chunk.copy()
                    chunk_copy["text"] = truncated_text
                    selected_chunks.append(chunk_copy)
                break
        
        logger.info(
            f"Selected {len(selected_chunks)}/{len(chunks)} chunks "
            f"(~{total_tokens} tokens) for context"
        )
        
        return selected_chunks
    
    def _combine_chunks_intelligently(
        self,
        chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:

        if not chunks:
            return []
        
        # Sort by start_time
        sorted_chunks = sorted(chunks, key=lambda x: x.get("start_time", 0.0))
        
        combined = []
        current_group = [sorted_chunks[0]]
        
        for chunk in sorted_chunks[1:]:
            last_chunk = current_group[-1]
            last_end = last_chunk.get("end_time", 0.0)
            current_start = chunk.get("start_time", 0.0)
            
            # If chunks are close (within 30 seconds) or overlapping, combine them
            if current_start - last_end < 30.0:
                current_group.append(chunk)
            else:
                # Save current group and start new one
                combined.append(self._merge_chunk_group(current_group))
                current_group = [chunk]
        
        # Add last group
        if current_group:
            combined.append(self._merge_chunk_group(current_group))
        
        return combined
    
    def _merge_chunk_group(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Merge a group of chunks into a single chunk"""
        if len(chunks) == 1:
            return chunks[0]
        
        # Combine text
        texts = [chunk.get("text", "").strip() for chunk in chunks]
        combined_text = " ".join(texts)
        
        # Get time range
        start_time = min(chunk.get("start_time", 0.0) for chunk in chunks)
        end_time = max(chunk.get("end_time", 0.0) for chunk in chunks)
        
        # Average similarity score
        similarities = [chunk.get("similarity_score", 0.0) for chunk in chunks]
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        
        return {
            "text": combined_text,
            "start_time": start_time,
            "end_time": end_time,
            "duration": end_time - start_time,
            "similarity_score": avg_similarity,
            "num_chunks_merged": len(chunks),
            "video_id": chunks[0].get("video_id"),
            "youtube_video_id": chunks[0].get("youtube_video_id"),
            "metadata": chunks[0].get("metadata", {})
        }
    
    def answer_question(
        self,
        question: str,
        context_chunks: List[Dict[str, Any]],
        video_info: Optional[Dict[str, Any]] = None,
        combine_chunks: bool = True,
        include_sources: bool = True,
        preferred_language: Optional[str] = None,
        context_type: str = "youtube",
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty")
        
        if not context_chunks:
            logger.warning("No context chunks provided to QA chain. Attempting to answer from general knowledge.")

        
        try:
            # Prepare context chunks
            if combine_chunks:
                context_chunks = self._combine_chunks_intelligently(context_chunks)
            
            # Format context to fit within token limit
            # Reserve tokens for: system prompt, question, response, formatting
            reserved_tokens = (
                settings.LLM_SYSTEM_PROMPT_TOKENS +
                estimate_tokens(question) +
                self.max_tokens +
                200  # Formatting overhead
            )
            available_context_tokens = self.max_context_tokens - reserved_tokens
            
            formatted_chunks = self._format_context_chunks(
                context_chunks,
                max_tokens=max(available_context_tokens, 500)  # Minimum 500 tokens
            )
            
            if not formatted_chunks and context_chunks:
                logger.warning("Chunks were provided but none could be formatted. Proceeding without context.")
            
            # Extract video info
            video_title = None
            video_duration = None
            if video_info:
                video_title = video_info.get("title")
                video_duration = video_info.get("duration_seconds")
            elif formatted_chunks:
                metadata = formatted_chunks[0].get("metadata", {})
                video_title = metadata.get("video_title")
            
            # Format prompt
            user_message = PromptTemplates.format_qa_prompt(
                question=question,
                context_chunks=formatted_chunks,
                video_title=video_title,
                video_duration=video_duration,
                context_type=context_type,
                chat_history=chat_history
            )
            
            # Format for Llama-3
            if context_type == "pdf":
                system_prompt = PromptTemplates.PDF_QA_SYSTEM_PROMPT
            else:
                system_prompt = PromptTemplates.YOUTUBE_QA_SYSTEM_PROMPT
                
            if preferred_language and isinstance(preferred_language, str) and preferred_language.strip():
                lang_name = preferred_language.strip()
                # Add strong language instruction with specific guidance
                if lang_name == "Roman Urdu":
                    system_prompt = system_prompt + f"\n\nCRITICAL LANGUAGE REQUIREMENT: You MUST answer in Roman Urdu (English script with Urdu words). Use English alphabet but Urdu vocabulary and grammar. Examples: 'Is video mein bataya gaya hai', 'kan' (ear), 'aankh' (eye). Do NOT use Urdu script (Arabic/Persian characters). Do NOT mix Hindi words."  # noqa: E501
                elif lang_name == "Urdu":
                    system_prompt = system_prompt + f"\n\nCRITICAL LANGUAGE REQUIREMENT: You MUST answer in Urdu language using Urdu script (Arabic/Persian characters). Use proper Urdu words: 'کان' (ear), 'آنکھ' (eye). Do NOT mix Hindi words or Roman Urdu. Use Urdu script and vocabulary only."  # noqa: E501
                else:
                    system_prompt = system_prompt + f"\n\nCRITICAL LANGUAGE REQUIREMENT: You MUST answer in {lang_name} language. If the question is in {lang_name}, respond in {lang_name}. Do NOT mix languages. Use {lang_name} script and vocabulary."  # noqa: E501
            full_prompt = format_llama_prompt(
                system_prompt=system_prompt,
                user_message=user_message
            )
            
            # Generate response
            import time
            t0_gen = time.perf_counter()
            logger.info(f"Generating answer for question: '{question[:50]}...'")
            response = generate_response(
                prompt=full_prompt,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                top_p=settings.LLM_TOP_P,
                repeat_penalty=settings.LLM_REPEAT_PENALTY
            )
            generation_ms = int((time.perf_counter() - t0_gen) * 1000)
            
            answer_text = response.get("text", "").strip()
            
            # Parse [Excerpt X] citations
            import re
            citation_pattern = r'\[Excerpt\s+(\d+)\]'
            matches = re.findall(citation_pattern, answer_text)
            
            cited_chunk_indices = set()
            for m in matches:
                idx = int(m) - 1
                if 0 <= idx < len(formatted_chunks):
                    cited_chunk_indices.add(idx)
                    
            # If the model didn't cite anything but we had chunks, fallback: assume it cited top chunk
            if not cited_chunk_indices and formatted_chunks:
                cited_chunk_indices.add(0)
                
            # Filter sources array to only include cited ones
            raw_sources = self._extract_sources(formatted_chunks, video_info, context_type)
            cited_sources = []
            
            # Re-map [Excerpt X] in text to [Y] where Y is 1-indexed count of cited sources
            index_map = {}
            for new_idx, orig_idx in enumerate(sorted(list(cited_chunk_indices)), 1):
                index_map[orig_idx] = new_idx
                # Append to cited sources
                source_obj = raw_sources[orig_idx].copy()
                source_obj["citation_index"] = new_idx
                if context_type == "pdf":
                    source_obj["source_name"] = formatted_chunks[orig_idx].get("metadata", {}).get("document_filename") or formatted_chunks[orig_idx].get("metadata", {}).get("filename") or "Document"
                    page = formatted_chunks[orig_idx].get("metadata", {}).get("page")
                    source_obj["source_detail"] = f"Page {page}" if page is not None else "Extract"
                else:
                    source_obj["source_name"] = video_title or "YouTube Video"
                    source_obj["source_detail"] = source_obj.get("timestamp", "Timestamp")
                cited_sources.append(source_obj)
                
            def replace_citation(match):
                orig_idx = int(match.group(1)) - 1
                if orig_idx in index_map:
                    return f"[{index_map[orig_idx]}]"
                return ""
                
            clean_answer_text = re.sub(citation_pattern, replace_citation, answer_text)
            
            # Calculate confidence based on similarity scores of cited chunks
            cited_chunks = [formatted_chunks[i] for i in cited_chunk_indices]
            confidence = self._calculate_confidence(cited_chunks) if cited_chunks else 0.0
            
            result = {
                "answer": clean_answer_text,
                "sources": cited_sources,
                "confidence": confidence,
                "tokens_used": response.get("tokens_total", 0),
                "tokens_prompt": response.get("tokens_prompt", 0),
                "tokens_generated": response.get("tokens_generated", 0),
                "model": response.get("model", "llama-3.1-8b-instruct"),
                "chunks_used": len(cited_chunks),
                "finish_reason": response.get("finish_reason", "unknown"),
                "generation_ms": generation_ms
            }
            
            logger.info(f"Generated answer using {result['tokens_used']} tokens, confidence: {confidence:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"QA generation failed: {str(e)}")
            return {
                "answer": f"An error occurred while generating the answer: {str(e)}",
                "sources": [],
                "confidence": 0.0,
                "tokens_used": 0,
                "error": str(e)
            }
    
    def _extract_sources(
        self,
        chunks: List[Dict[str, Any]],
        video_info: Optional[Dict[str, Any]] = None,
        context_type: str = "youtube"
    ) -> List[Dict[str, Any]]:
        """Extract source citations from chunks"""
        sources = []
        seen_timestamps = set()
        
        for chunk in chunks:
            start_time = chunk.get("start_time", 0.0)
            end_time = chunk.get("end_time", 0.0)
            
            if context_type == "youtube":
                # Create timestamp key to avoid duplicates
                timestamp_key = f"{start_time:.1f}-{end_time:.1f}"
                if timestamp_key in seen_timestamps:
                    continue
                seen_timestamps.add(timestamp_key)
                
                # Format timestamp with hours (HH:MM:SS)
                start_hours = int(start_time // 3600)
                start_min = int((start_time % 3600) // 60)
                start_sec = int(start_time % 60)
                end_hours = int(end_time // 3600)
                end_min = int((end_time % 3600) // 60)
                end_sec = int(end_time % 60)
                
                if start_hours > 0 or end_hours > 0:
                    timestamp = f"{start_hours:02d}:{start_min:02d}:{start_sec:02d} - {end_hours:02d}:{end_min:02d}:{end_sec:02d}"
                else:
                    timestamp = f"{start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d}"
            else:
                page = chunk.get("metadata", {}).get("page")
                timestamp = f"Page {page}" if page is not None else "Document Extract"
                
                # Check duplicates by chunk_id or text
                chunk_id = chunk.get("chunk_id") or chunk.get("id")
                timestamp_key = str(chunk_id) if chunk_id else str(hash(chunk.get("text", "")))
                if timestamp_key in seen_timestamps:
                    continue
                seen_timestamps.add(timestamp_key)
            
            chunk_text = chunk.get("text", "").strip()
            text_preview = chunk_text[:200] + "..." if len(chunk_text) > 200 else chunk_text
            
            source = {
                "timestamp": timestamp,
                "start_time": start_time,
                "end_time": end_time,
                "similarity_score": chunk.get("similarity_score", 0.0),
                "text_preview": text_preview,
                "text": chunk_text  # Full text for better display
            }
            
            if video_info:
                source["video_title"] = video_info.get("title")
                source["video_id"] = video_info.get("video_id")
                source["youtube_video_id"] = video_info.get("youtube_video_id")
            
            sources.append(source)
        
        return sources
    
    def _calculate_confidence(self, chunks: List[Dict[str, Any]]) -> float:

        if not chunks:
            return 0.0
        
        similarities = [chunk.get("similarity_score", 0.0) for chunk in chunks]
        
        # Weighted average (higher weight for top chunks)
        weights = [1.0 / (i + 1) for i in range(len(similarities))]
        total_weight = sum(weights)
        
        weighted_avg = sum(s * w for s, w in zip(similarities, weights)) / total_weight
        
        # Normalize to 0-1 range (assuming similarity scores are 0-1)
        confidence = min(max(weighted_avg, 0.0), 1.0)
        
        return round(confidence, 3)


def get_qa_chain(
    max_context_tokens: Optional[int] = None,
    temperature: Optional[float] = None
) -> QAChain:
    """Get QA chain instance"""
    return QAChain(
        max_context_tokens=max_context_tokens,
        temperature=temperature
    )

