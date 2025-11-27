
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
        # For summarization, we need more tokens
        self.max_context_tokens = max_context_tokens or (settings.LLM_N_CTX - 1000)
        self.temperature = temperature or (settings.LLM_TEMPERATURE * 0.8)  # Slightly lower for summaries
        self.max_tokens = max_tokens or (settings.LLM_MAX_TOKENS * 2)  # More tokens for summaries
        
        # Verify model is loaded
        if not get_llama_model():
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
            
            # Format for Llama-3
            full_prompt = format_llama_prompt(
                system_prompt=PromptTemplates.SUMMARIZATION_SYSTEM_PROMPT,
                user_message=user_message
            )
            
            # Optimize max_tokens based on summary type for faster generation
            # Lower max_tokens = faster generation (LLM stops earlier)
            summary_max_tokens = {
                "short": min(200, self.max_tokens // 3),      # ~200 tokens for short (faster)
                "medium": min(500, self.max_tokens // 2),    # ~500 tokens for medium
                "detailed": self.max_tokens                    # Full tokens for detailed
            }
            actual_max_tokens = summary_max_tokens.get(summary_type, self.max_tokens // 2)
            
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
            logger.error(f"Summarization failed: {str(e)}")
            return {
                "summary": f"An error occurred while generating the summary: {str(e)}",
                "summary_type": summary_type,
                "key_points": [],
                "key_points_count": 0,
                "tokens_used": 0,
                "error": str(e)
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
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check for bullet points
            if line.startswith(('-', '•', '*', '·')):
                point = line[1:].strip()
                if point:
                    key_points.append(point)
            # Check for numbered lists
            elif line and line[0].isdigit() and (line[1:3] in ('. ', ') ', ': ')):
                point = line.split('. ', 1)[-1] if '. ' in line else line.split(') ', 1)[-1] if ') ' in line else line.split(': ', 1)[-1]
                if point:
                    key_points.append(point)
            # Check for main sentences (capitalized, ends with period)
            elif line and line[0].isupper() and line.endswith('.'):
                if len(line) > 20:  # Only longer sentences
                    key_points.append(line)
        
        # If no structured points found, split by sentences
        if not key_points:
            sentences = summary_text.split('. ')
            key_points = [s.strip() + '.' for s in sentences if len(s.strip()) > 20][:10]
        
        return key_points[:15]  # Limit to 15 key points
    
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

