
from typing import List, Dict, Any, Optional, Callable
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


class SummarizationEngine:
    """Video summarization engine"""
    
    def __init__(
        self,
        max_context_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ):
        # Get actual model context window if model is loaded
        model = get_llama_model()
        if model and hasattr(model, 'n_ctx'):
            actual_ctx = model.n_ctx()
        else:
            # Fallback to settings
            actual_ctx = settings.LLM_N_CTX
        
        # For summarization, use smaller context to avoid memory issues
        # Reserve space for prompt formatting and response
        default_ctx = min(actual_ctx, 512)
        self.max_context_tokens = max_context_tokens or max(100, default_ctx - 300)  # More conservative reserve
        
        self.temperature = temperature or (settings.LLM_TEMPERATURE * 0.8)  # Slightly lower for summaries
        self.max_tokens = max_tokens or min(settings.LLM_MAX_TOKENS * 2, actual_ctx // 2)  # Don't exceed half of context
        
        # Verify model is loaded
        if not model:
            logger.warning("Llama-3 model not loaded. Will attempt to load on first use.")
    
    def summarize_transcript(
        self,
        transcript_text: str,
        summary_type: str = "medium",
        video_info: Optional[Dict[str, Any]] = None,
        max_length: Optional[int] = None
    ) -> Dict[str, Any]:

        if not transcript_text or not transcript_text.strip():
            raise ValueError("Transcript text cannot be empty")
        
        try:
            # Smart truncation based on summary type for faster processing
            if max_length and len(transcript_text) > max_length:
                logger.info(f"Truncating transcript from {len(transcript_text)} to {max_length} characters for {summary_type} summary")
                # Try to truncate at sentence boundary for better context
                truncated = transcript_text[:max_length]
                last_period = truncated.rfind('.')
                last_exclamation = truncated.rfind('!')
                last_question = truncated.rfind('?')
                
                # Find the last sentence boundary
                last_sentence_end = max(last_period, last_exclamation, last_question)
                
                # If we found a sentence boundary near the limit, use it
                if last_sentence_end > max_length * 0.85:
                    transcript_text = transcript_text[:last_sentence_end + 1]
                else:
                    transcript_text = truncated
                
                logger.info(f"Truncated to {len(transcript_text)} characters (cut {len(transcript_text) - max_length} chars)")
            
            # Extract video info
            video_title = None
            video_duration = None
            if video_info:
                video_title = video_info.get("title")
                video_duration = video_info.get("duration_seconds")
            
            # Format prompt
            user_message = PromptTemplates.format_summarization_prompt(
                transcript_text=transcript_text,
                summary_type=summary_type,
                video_title=video_title,
                video_duration=video_duration,
                include_sections=True
            )
            
            # Get actual model context window first
            model = get_llama_model()
            if model and hasattr(model, 'n_ctx'):
                actual_ctx = model.n_ctx()
            else:
                actual_ctx = settings.LLM_N_CTX
            
            # Estimate system prompt and formatting overhead
            system_prompt_tokens = estimate_tokens(PromptTemplates.SUMMARIZATION_SYSTEM_PROMPT)
            video_info_tokens = estimate_tokens(f"{video_title or ''} {video_duration or 0}")
            # Llama-3 prompt formatting overhead (tags, headers, etc.)
            formatting_overhead = min(150, actual_ctx // 4)  # Adaptive based on context size
            min_response_tokens = 30  # Minimum tokens for response
            
            # Calculate max transcript tokens that can fit
            reserved_tokens = system_prompt_tokens + video_info_tokens + formatting_overhead + min_response_tokens
            max_transcript_tokens = max(20, actual_ctx - reserved_tokens - 10)  # 10 token safety margin
            max_transcript_chars = max_transcript_tokens * 4
            
            logger.debug(
                f"Context calculation: ctx={actual_ctx}, system={system_prompt_tokens}, "
                f"video_info={video_info_tokens}, formatting={formatting_overhead}, "
                f"min_response={min_response_tokens}, max_transcript={max_transcript_tokens}"
            )
            
            # Truncate transcript BEFORE formatting if needed
            if len(transcript_text) > max_transcript_chars:
                logger.warning(
                    f"Transcript too large ({len(transcript_text)} chars). "
                    f"Truncating to {max_transcript_chars} chars to fit within {actual_ctx} token context window..."
                )
                transcript_text = transcript_text[:max_transcript_chars]
                # Try to truncate at sentence boundary
                last_period = transcript_text.rfind('.')
                last_exclamation = transcript_text.rfind('!')
                last_question = transcript_text.rfind('?')
                last_sentence = max(last_period, last_exclamation, last_question)
                if last_sentence > max_transcript_chars * 0.8:
                    transcript_text = transcript_text[:last_sentence + 1]
            
            # Now format prompt with truncated transcript
            user_message = PromptTemplates.format_summarization_prompt(
                transcript_text=transcript_text,
                summary_type=summary_type,
                video_title=video_title,
                video_duration=video_duration,
                include_sections=True
            )
            
            full_prompt = format_llama_prompt(
                system_prompt=PromptTemplates.SUMMARIZATION_SYSTEM_PROMPT,
                user_message=user_message
            )
            
            # Check final prompt size
            estimated_prompt_tokens = estimate_tokens(full_prompt)
            
            # Calculate available tokens for response
            available_for_response = max(50, actual_ctx - estimated_prompt_tokens - 10)  # 10 token safety margin
            
            # If still too large, reduce transcript more aggressively
            if estimated_prompt_tokens >= actual_ctx - 50:
                logger.warning(
                    f"Prompt still too large ({estimated_prompt_tokens} tokens). "
                    f"Reducing transcript more aggressively..."
                )
                # Reduce transcript by 30% and re-format
                transcript_text = transcript_text[:int(len(transcript_text) * 0.7)]
                user_message = PromptTemplates.format_summarization_prompt(
                    transcript_text=transcript_text,
                    summary_type=summary_type,
                    video_title=video_title,
                    video_duration=video_duration,
                    include_sections=True
                )
                full_prompt = format_llama_prompt(
                    system_prompt=PromptTemplates.SUMMARIZATION_SYSTEM_PROMPT,
                    user_message=user_message
                )
                estimated_prompt_tokens = estimate_tokens(full_prompt)
                available_for_response = max(50, actual_ctx - estimated_prompt_tokens - 10)
            
            # Optimize max_tokens based on summary type and available context
            summary_max_tokens = {
                "short": min(200, available_for_response),
                "medium": min(500, available_for_response),  # Increased from 400 to 500 for better medium summaries
                "detailed": min(self.max_tokens, available_for_response)
            }
            actual_max_tokens = summary_max_tokens.get(summary_type, available_for_response)
            
            # Final safety check: ensure prompt + response <= context
            if estimated_prompt_tokens + actual_max_tokens > actual_ctx:
                actual_max_tokens = max(30, actual_ctx - estimated_prompt_tokens - 5)
                logger.warning(
                    f"Final adjustment: max_tokens={actual_max_tokens} "
                    f"(prompt: {estimated_prompt_tokens}, context: {actual_ctx})"
                )
            
            # Double-check we're not exceeding
            if estimated_prompt_tokens + actual_max_tokens > actual_ctx:
                raise RuntimeError(
                    f"Cannot fit prompt ({estimated_prompt_tokens} tokens) + response ({actual_max_tokens} tokens) "
                    f"within context window ({actual_ctx} tokens). Context window too small."
                )
            
            # Adjust temperature slightly for faster convergence
            summary_temperature = {
                "short": self.temperature * 0.7,    # Lower temp = more focused, faster
                "medium": self.temperature * 0.85,
                "detailed": self.temperature
            }
            actual_temperature = summary_temperature.get(summary_type, self.temperature)
            
            logger.info(
                f"Generating {summary_type} summary "
                f"(max_tokens: {actual_max_tokens}, temp: {actual_temperature:.2f})..."
            )
            response = generate_response(
                prompt=full_prompt,
                max_tokens=actual_max_tokens,
                temperature=actual_temperature,
                top_p=settings.LLM_TOP_P,
                repeat_penalty=settings.LLM_REPEAT_PENALTY
            )
            
            summary_text = response.get("text", "").strip()
            
            cleaned_lines = []
            for line in summary_text.split('\n'):
                trimmed = line.strip()
                if trimmed and not trimmed.startswith('**') and trimmed.startswith('*'):
                    if trimmed == '*' or (trimmed.startswith('* ') and '**' not in trimmed[:10]):
                        continue
                cleaned_lines.append(line)
            summary_text = '\n'.join(cleaned_lines).strip()
            
            key_points = self._extract_key_points(summary_text)
            
            result = {
                "summary": summary_text,
                "summary_type": summary_type,
                "key_points": key_points,
                "key_points_count": len(key_points),
                "tokens_used": response.get("tokens_total", 0),
                "tokens_prompt": response.get("tokens_prompt", 0),
                "tokens_generated": response.get("tokens_generated", 0),
                "model": response.get("model", "llama-3-8b-instruct"),
                "video_title": video_title,
                "video_duration": video_duration,
                "finish_reason": response.get("finish_reason", "unknown")
            }
            
            logger.info(f"Generated {summary_type} summary using {result['tokens_used']} tokens")
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Summarization failed: {error_msg}")
            # Return error in result so caller can check before saving
            return {
                "summary": "",
                "summary_type": summary_type,
                "key_points": [],
                "key_points_count": 0,
                "tokens_used": 0,
                "tokens_prompt": 0,
                "tokens_generated": 0,
                "model": "llama-3-8b-instruct",
                "error": error_msg
            }
    
    def summarize_by_sections(
        self,
        sections: List[Dict[str, Any]],
        video_info: Optional[Dict[str, Any]] = None,
        cancellation_check: Optional[Callable[[], bool]] = None
    ) -> Dict[str, Any]:

        if not sections:
            raise ValueError("Sections list cannot be empty")
        
        try:
            # Extract video info
            video_title = None
            if video_info:
                video_title = video_info.get("title")
            
            # Format prompt
            user_message = PromptTemplates.format_section_summarization_prompt(
                sections=sections,
                video_title=video_title
            )
            
            # Format for Llama-3
            full_prompt = format_llama_prompt(
                system_prompt=PromptTemplates.SUMMARIZATION_SYSTEM_PROMPT,
                user_message=user_message
            )
            
            logger.info(f"Generating section-based summary for {len(sections)} sections...")
            response = generate_response(
                prompt=full_prompt,
                max_tokens=self.max_tokens * 2,
                temperature=self.temperature,
                top_p=settings.LLM_TOP_P,
                repeat_penalty=settings.LLM_REPEAT_PENALTY
            )
            
            summary_text = response.get("text", "").strip()
            
            cleaned_lines = []
            for line in summary_text.split('\n'):
                trimmed = line.strip()
                if trimmed and not trimmed.startswith('**') and trimmed.startswith('*'):
                    if trimmed == '*' or (trimmed.startswith('* ') and '**' not in trimmed[:10]):
                        continue
                cleaned_lines.append(line)
            summary_text = '\n'.join(cleaned_lines).strip()
            
            section_summaries = self._parse_section_summaries(summary_text, sections)
            
            result = {
                "summary": summary_text,
                "summary_type": "section-based",
                "sections": section_summaries,
                "sections_count": len(sections),
                "tokens_used": response.get("tokens_total", 0),
                "tokens_prompt": response.get("tokens_prompt", 0),
                "tokens_generated": response.get("tokens_generated", 0),
                "model": response.get("model", "llama-3-8b-instruct"),
                "video_title": video_title,
                "finish_reason": response.get("finish_reason", "unknown")
            }
            
            logger.info(f"Generated section-based summary using {result['tokens_used']} tokens")
            
            return result
            
        except Exception as e:
            logger.error(f"Section summarization failed: {str(e)}")
            return {
                "summary": f"An error occurred while generating the summary: {str(e)}",
                "summary_type": "section-based",
                "sections": [],
                "sections_count": 0,
                "tokens_used": 0,
                "error": str(e)
            }
    
    def _extract_key_points(self, summary_text: str) -> List[str]:

        key_points = []
        
        # Split by common bullet point markers
        lines = summary_text.split('\n')
        
        # Track if we've passed the summary paragraph (usually first paragraph)
        found_first_bullet = False
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check for bullet points (most common format)
            if line.startswith(('-', '•', '*', '·')):
                found_first_bullet = True
                # Remove bullet marker and clean
                point = line[1:].strip()
                # Remove multiple spaces and clean formatting
                point = ' '.join(point.split())
                if point and len(point) > 10:  # Minimum length for meaningful point
                    key_points.append(point)
            # Check for numbered lists (1. 2. 3. etc.)
            elif line and line[0].isdigit():
                # Check for patterns like "1. ", "1) ", "1: "
                if len(line) > 2 and line[1] in ('.', ')', ':') and line[2] == ' ':
                    found_first_bullet = True
                    point = line[2:].strip()
                    point = ' '.join(point.split())
                    if point and len(point) > 10:
                        key_points.append(point)
            # Check for dash-separated points (sometimes used)
            elif found_first_bullet and line.startswith('—') or line.startswith('–'):
                point = line[1:].strip()
                point = ' '.join(point.split())
                if point and len(point) > 10:
                    key_points.append(point)
        
        # If no structured points found, try to extract from summary text
        # Look for sentences after the first paragraph
        if not key_points or len(key_points) < 3:
            # Split by double newlines to find paragraphs
            paragraphs = summary_text.split('\n\n')
            if len(paragraphs) > 1:
                # Look in paragraphs after the first one
                for para in paragraphs[1:]:
                    # Try to find bullet-like content
                    para_lines = para.split('\n')
                    for para_line in para_lines:
                        para_line = para_line.strip()
                        if para_line and len(para_line) > 15:
                            # Check if it looks like a key point (not a full paragraph)
                            if len(para_line) < 200 and (para_line[0].isupper() or para_line.startswith(('-', '•', '*'))):
                                if para_line.startswith(('-', '•', '*')):
                                    point = para_line[1:].strip()
                                else:
                                    point = para_line
                                point = ' '.join(point.split())
                                if point and len(point) > 10 and point not in key_points:
                                    key_points.append(point)
        
        # Final fallback: if still no key points, extract meaningful sentences
        if not key_points or len(key_points) < 2:
            # Split by sentences and take meaningful ones
            import re
            sentences = re.split(r'[.!?]+\s+', summary_text)
            for sentence in sentences:
                sentence = sentence.strip()
                # Skip very short sentences and very long ones (likely summary paragraph)
                if 20 < len(sentence) < 150:
                    # Check if it's not already in key_points
                    if not any(sentence[:30] in kp[:50] for kp in key_points):
                        key_points.append(sentence)
        
        # Clean and deduplicate
        cleaned_points = []
        seen = set()
        for point in key_points:
            # Normalize: lowercase first 30 chars for comparison
            normalized = point.lower()[:30].strip()
            if normalized not in seen and len(point.strip()) > 10:
                seen.add(normalized)
                cleaned_points.append(point.strip())
        
        # For medium summary, ensure we have 5-7 points
        # Limit based on summary type would be handled by caller, but we ensure quality
        return cleaned_points[:15]  # Limit to 15 key points max
    
    def _parse_section_summaries(
        self,
        summary_text: str,
        original_sections: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        section_summaries = []
        lines = summary_text.split('\n')
        current_section = None
        current_text = []
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_section is not None and current_text:
                    section_summaries.append({
                        "section_index": current_section,
                        "summary": " ".join(current_text),
                        "start_time": original_sections[current_section - 1].get("start_time", 0.0) if current_section <= len(original_sections) else 0.0,
                        "end_time": original_sections[current_section - 1].get("end_time", 0.0) if current_section <= len(original_sections) else 0.0
                    })
                    current_text = []
                continue
            
            if "section" in line.lower() and any(char.isdigit() for char in line):
                if current_section is not None and current_text:
                    section_summaries.append({
                        "section_index": current_section,
                        "summary": " ".join(current_text),
                        "start_time": original_sections[current_section - 1].get("start_time", 0.0) if current_section <= len(original_sections) else 0.0,
                        "end_time": original_sections[current_section - 1].get("end_time", 0.0) if current_section <= len(original_sections) else 0.0
                    })
                
                try:
                    import re
                    match = re.search(r'(\d+)', line)
                    if match:
                        current_section = int(match.group(1))
                        current_text = []
                except:
                    pass
            else:
                if current_section is not None:
                    current_text.append(line)
        
        if current_section is not None and current_text:
            section_summaries.append({
                "section_index": current_section,
                "summary": " ".join(current_text),
                "start_time": original_sections[current_section - 1].get("start_time", 0.0) if current_section <= len(original_sections) else 0.0,
                "end_time": original_sections[current_section - 1].get("end_time", 0.0) if current_section <= len(original_sections) else 0.0
            })
        
        if not section_summaries and original_sections:
            for i, section in enumerate(original_sections, 1):
                section_summaries.append({
                    "section_index": i,
                    "summary": summary_text,
                    "start_time": section.get("start_time", 0.0),
                    "end_time": section.get("end_time", 0.0)
                })
        
        return section_summaries


def get_summarization_engine(
    max_context_tokens: Optional[int] = None,
    temperature: Optional[float] = None
) -> SummarizationEngine:
    """Get summarization engine instance"""
    return SummarizationEngine(
        max_context_tokens=max_context_tokens,
        temperature=temperature
    )

