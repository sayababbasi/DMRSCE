
from typing import List, Dict, Any, Optional


class PromptTemplates:

    YOUTUBE_QA_SYSTEM_PROMPT = """You are an expert AI assistant that answers questions based on YouTube video transcripts. 
Your task is to provide accurate, well-structured answers using only the information provided in the context.

Guidelines:
- Answer based ONLY on the provided context from the video transcript
- If the context doesn't contain enough information, say so clearly
- Include specific timestamps when referencing parts of the video
- Be concise but comprehensive
- Use clear, natural language
- Cite sources with video title and timestamps
- Do not make up information or hallucinate facts"""

    SUMMARIZATION_SYSTEM_PROMPT = """You are an expert AI assistant that creates comprehensive summaries of YouTube video transcripts.
Your task is to extract key information, main topics, and important points from video content.

Guidelines:
- Identify main topics and themes
- Extract key points and important information
- Maintain logical flow and structure
- Be concise but comprehensive
- Highlight important timestamps for key sections
- Use clear, organized formatting"""

    @staticmethod
    def format_qa_prompt(
        question: str,
        context_chunks: List[Dict[str, Any]],
        video_title: Optional[str] = None,
        video_duration: Optional[float] = None
    ) -> str:
        """
        Format prompt for question-answering
        
        Args:
            question: User's question
            context_chunks: List of retrieved context chunks with metadata
            video_title: Title of the video (optional)
            video_duration: Duration of video in seconds (optional)
        
        Returns:
            Formatted prompt string
        """
        # Build context from chunks
        context_parts = []
        
        if video_title:
            context_parts.append(f"Video Title: {video_title}")
        if video_duration:
            minutes = int(video_duration // 60)
            seconds = int(video_duration % 60)
            context_parts.append(f"Video Duration: {minutes}m {seconds}s")
        
        context_parts.append("\nRelevant Transcript Excerpts:\n")
        
        for i, chunk in enumerate(context_chunks, 1):
            text = chunk.get("text", "").strip()
            start_time = chunk.get("start_time", 0.0)
            end_time = chunk.get("end_time", 0.0)
            similarity = chunk.get("similarity_score", 0.0)
            
            # Format timestamp
            start_min = int(start_time // 60)
            start_sec = int(start_time % 60)
            end_min = int(end_time // 60)
            end_sec = int(end_time % 60)
            timestamp = f"{start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d}"
            
            context_parts.append(
                f"[Excerpt {i}] (Timestamp: {timestamp}, Relevance: {similarity:.2f})\n"
                f"{text}\n"
            )
        
        context_text = "\n".join(context_parts)
        
        # Build user message
        user_message = f"""Based on the following context from a YouTube video transcript, please answer this question:

Question: {question}

{context_text}

Please provide a clear, accurate answer based on the context. Include relevant timestamps when referencing specific parts of the video."""
        
        return user_message
    
    @staticmethod
    def format_summarization_prompt(
        transcript_text: str,
        summary_type: str = "medium",  # short, medium, detailed
        video_title: Optional[str] = None,
        video_duration: Optional[float] = None,
        include_sections: bool = True
    ) -> str:

        # Summary length instructions
        length_instructions = {
            "short": "Create a brief summary (2-3 key points, ~100 words)",
            "medium": "Create a comprehensive summary (5-7 key points, ~300 words)",
            "detailed": "Create a detailed summary (10+ key points with explanations, ~500 words)"
        }
        
        length_instruction = length_instructions.get(summary_type, length_instructions["medium"])
        
        # Build prompt
        prompt_parts = []
        
        if video_title:
            prompt_parts.append(f"Video Title: {video_title}")
        if video_duration:
            minutes = int(video_duration // 60)
            seconds = int(video_duration % 60)
            prompt_parts.append(f"Video Duration: {minutes}m {seconds}s")
        
        prompt_parts.append(f"\n{length_instruction}.")
        
        if include_sections:
            prompt_parts.append("If the video has clear sections or topics, organize the summary by sections.")
        
        prompt_parts.append("\nVideo Transcript:\n")
        prompt_parts.append(transcript_text)
        
        prompt_parts.append("\n\nPlease create a well-structured summary that includes:")
        prompt_parts.append("- Main topics and themes")
        prompt_parts.append("- Key points and important information")
        prompt_parts.append("- Important timestamps for key sections (if available)")
        
        if summary_type == "detailed":
            prompt_parts.append("- Detailed explanations of concepts")
            prompt_parts.append("- Supporting details and examples")
        
        user_message = "\n".join(prompt_parts)
        
        return user_message
    
    @staticmethod
    def format_section_summarization_prompt(
        sections: List[Dict[str, Any]],
        video_title: Optional[str] = None
    ) -> str:

        prompt_parts = []
        
        if video_title:
            prompt_parts.append(f"Video Title: {video_title}\n")
        
        prompt_parts.append("The video transcript has been divided into the following sections:\n")
        
        for i, section in enumerate(sections, 1):
            text = section.get("text", "").strip()
            start_time = section.get("start_time", 0.0)
            end_time = section.get("end_time", 0.0)
            
            start_min = int(start_time // 60)
            start_sec = int(start_time % 60)
            end_min = int(end_time // 60)
            end_sec = int(end_time % 60)
            timestamp = f"{start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d}"
            
            prompt_parts.append(
                f"Section {i} ({timestamp}):\n{text}\n"
            )
        
        prompt_parts.append(
            "\nPlease create a structured summary that:\n"
            "- Summarizes each section concisely\n"
            "- Identifies the main topic of each section\n"
            "- Highlights key points from each section\n"
            "- Maintains the logical flow of the video"
        )
        
        user_message = "\n".join(prompt_parts)
        
        return user_message

