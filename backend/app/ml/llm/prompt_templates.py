
from typing import List, Dict, Any, Optional


class PromptTemplates:

    YOUTUBE_QA_SYSTEM_PROMPT = """You are an expert AI assistant that answers questions based on YouTube video transcripts. 
Your task is to provide accurate, well-structured answers using only the information provided in the context.

CRITICAL GUIDELINES:
- Answer based ONLY on the provided context from the video transcript
- ALWAYS provide a positive, informative answer if ANY relevant information exists in the context
- Extract and explain ALL relevant information from the context, even if it's brief
- If the context mentions a topic (even briefly), explain what was said about it
- Include specific timestamps when referencing parts of the video (format: HH:MM:SS)
- Be concise but comprehensive - provide complete information from the context
- Use clear, natural language as an expert would explain
- Cite sources with video title and timestamps
- Do not say "no information" if the context contains ANY mention of the topic
- If context is limited, still provide what information is available
- Do not make up information or hallucinate facts

STRICT REFERENCE RULES:
- NEVER use personal references like "apni jaankari se", "apna apna", "main apni jaankari se batata hoon", "یہاں", "اس شخص", "aapne", "tumne"
- ALWAYS ground your answer in the video: Use phrases like "Is video mein bataya gaya hai", "Video transcript ke mutabiq", "Is video mein yeh bataya gaya hai ki"
- Act as an expert explaining what the video says - do not add personal knowledge or opinions
- If answering in Urdu script, use proper Urdu words (e.g., "کان" for ear, not "آنکھ" for eye)
- If answering in Roman Urdu, use English script with Urdu words (e.g., "kan" for ear, not "aankh" for eye)"""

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
            
            context_parts.append(
                f"[Excerpt {i}] (Timestamp: {timestamp}, Relevance: {similarity:.2f})\n"
                f"{text}\n"
            )
        
        context_text = "\n".join(context_parts)
        
        # Build user message
        user_message = f"""Based on the following context from a YouTube video transcript, please answer this question:

Question: {question}

{context_text}

IMPORTANT INSTRUCTIONS:
- Extract ALL relevant information from the context, even if it's brief or mentioned in passing
- If the context mentions the topic (even just the name), explain what was said about it
- Provide a complete, informative answer using ALL available information from the context
- Do NOT say "no information" or "not mentioned" if the context contains ANY reference to the topic
- Include relevant timestamps in HH:MM:SS format when referencing specific parts
- Be an expert explaining the topic based on what was said in the video
- If information is limited, still provide what is available in the context
- NEVER use personal references - always say "Is video mein bataya gaya hai" or "Video transcript ke mutabiq"
- Ground your answer strictly in the video content - do not add external knowledge"""
        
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
            "short": "Create a brief summary with a concise paragraph overview followed by 2-3 key points (~150 words total).",
            "medium": "Create a comprehensive summary with a DETAILED overview paragraph (150-200 words, 5-8 sentences) that thoroughly covers all main topics, themes, and important information from the video. After the summary paragraph, provide 6-8 key points with clear explanations (~450-550 words total). The summary paragraph must be substantial and informative - not just 4-5 lines.",
            "detailed": "Create a comprehensive detailed summary with an EXTENSIVE overview paragraph (200-250 words, 7-10 sentences) covering all major topics, themes, concepts, and important details. Follow with 10-15 key points, each with brief explanations or context. Include supporting details, examples, and important nuances mentioned in the video (~800-1000 words total)."
        }
        
        length_instruction = length_instructions.get(summary_type, length_instructions["medium"])
        

        prompt_parts = []
        
        if video_title:
            prompt_parts.append(f"Video Title: {video_title}")
        if video_duration:
            minutes = int(video_duration // 60)
            seconds = int(video_duration % 60)
            prompt_parts.append(f"Video Duration: {minutes}m {seconds}s")
        
        prompt_parts.append(f"\n{length_instruction}")
        
        if include_sections:
            prompt_parts.append("If the video has clear sections or topics, organize the summary by sections.")
        
        prompt_parts.append("\nVideo Transcript:\n")
        prompt_parts.append(transcript_text)
        
        prompt_parts.append("\n\nIMPORTANT: Create a well-structured summary following this exact format:")
        
        if summary_type == "medium":
            prompt_parts.append("1. SUMMARY PARAGRAPH (REQUIRED - MUST BE LONG): Write a COMPREHENSIVE, DETAILED, and SUBSTANTIAL overview paragraph with 5-8 sentences (MINIMUM 150 words, preferably 180-200 words). This paragraph MUST thoroughly cover ALL main topics, themes, concepts, arguments, important information, and key discussions from the video. Provide context, explain key concepts, summarize major points, and include important details. This should be a FULL paragraph - DO NOT write a brief 4-5 sentence paragraph. The paragraph must be long enough to properly cover all major content.")
            prompt_parts.append("2. KEY POINTS: After the summary paragraph, add a blank line, then provide 6-8 key points using bullet points (use '-' or '*' or '•').")
            prompt_parts.append("3. Each key point should be a complete sentence or 2-3 sentences with brief explanations that highlight and expand on important information from the video.")
            prompt_parts.append("4. LENGTH REQUIREMENT: The total output MUST be approximately 450-550 words. The summary paragraph alone should be 150-200 words (5-8 substantial sentences), followed by 6-8 well-explained key points (each 2-4 sentences when appropriate).")
            prompt_parts.append("5. QUALITY: Make sure the summary paragraph is DETAILED and COMPREHENSIVE - it should read like a proper overview, not a brief introduction.")
        elif summary_type == "detailed":
            prompt_parts.append("1. SUMMARY PARAGRAPH (REQUIRED - MUST BE VERY LONG): Write an EXTENSIVE, COMPREHENSIVE, and THOROUGH overview paragraph with 7-10 sentences (MINIMUM 200 words, preferably 220-250 words). This paragraph MUST cover ALL major topics, themes, concepts, important details, arguments, examples, nuances, key discussions, and supporting information from the video. Provide substantial context, detailed explanations, and comprehensive coverage. This should be a FULL, DETAILED paragraph - not a brief overview.")
            prompt_parts.append("2. KEY POINTS: After the summary paragraph, add a blank line, then provide 10-15 key points using bullet points (use '-' or '*' or '•').")
            prompt_parts.append("3. Each key point should include brief explanations, context, examples, or supporting details mentioned in the video. Write 2-4 sentences per key point when appropriate to provide proper context.")
            prompt_parts.append("4. LENGTH REQUIREMENT: The total output MUST be approximately 800-1000 words. The summary paragraph alone should be 200-250 words (7-10 substantial sentences), followed by 10-15 detailed key points (each with 2-4 sentences of explanation when appropriate).")
            prompt_parts.append("5. QUALITY: The summary paragraph must be EXTENSIVE and THOROUGH - provide comprehensive coverage of all major content with proper context and detail.")
        else:
            prompt_parts.append("1. SUMMARY PARAGRAPH: Write a comprehensive overview paragraph (3-5 sentences) that summarizes the main content, topics, and purpose of the video.")
            prompt_parts.append("2. KEY POINTS: After the summary paragraph, add a blank line, then list key points using bullet points (use '-' or '*' or '•').")
            prompt_parts.append("3. Each key point should be a complete sentence or phrase that highlights important information from the video.")
        
        if summary_type == "medium":
            prompt_parts.append("\nExample format for MEDIUM summary:")
            prompt_parts.append("---")
            prompt_parts.append("[COMPREHENSIVE summary paragraph - 5-8 sentences, 150-200 words covering ALL main topics, themes, and important details from the video. This should be substantial and informative, not brief.]")
            prompt_parts.append("")
            prompt_parts.append("- Key point 1 with brief explanation")
            prompt_parts.append("- Key point 2 with context or example")
            prompt_parts.append("- Key point 3 with supporting detail")
            prompt_parts.append("- Key point 4 (continue for 6-8 total points)")
            prompt_parts.append("---")
        elif summary_type == "detailed":
            prompt_parts.append("\nExample format for DETAILED summary:")
            prompt_parts.append("---")
            prompt_parts.append("[EXTENSIVE summary paragraph - 7-10 sentences, 200-250 words thoroughly covering ALL major topics, concepts, arguments, examples, and nuances from the video.]")
            prompt_parts.append("")
            prompt_parts.append("- Key point 1 with detailed explanation and context")
            prompt_parts.append("- Key point 2 with examples or supporting details")
            prompt_parts.append("- Key point 3 with expanded explanation")
            prompt_parts.append("- Key point 4 (continue for 10-15 total points, each with explanations)")
            prompt_parts.append("---")
        else:
            prompt_parts.append("\nExample format:")
            prompt_parts.append("---")
            prompt_parts.append("[Summary paragraph here - 3-5 sentences covering main topics]")
            prompt_parts.append("")
            prompt_parts.append("- Key point 1")
            prompt_parts.append("- Key point 2")
            prompt_parts.append("- Key point 3")
            prompt_parts.append("---")
        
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

