import json
import asyncio
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session
from app.core.utils import get_logger
from app.core.config import get_settings
from app.api.auth import get_current_user_dependency
from app.db.models import User
from app.ml.llm.llama_runner import generate_response

settings = get_settings()
router = APIRouter(prefix="/api/code", tags=["code"])
logger = get_logger()

class CodeReviewRequest(BaseModel):
    code: Optional[str] = None
    language: str = "auto"
    messages: List[Dict[str, str]] = []

SYSTEM_PROMPT = """You are an expert code reviewer and software engineer with deep knowledge across all major programming languages including Python, JavaScript, TypeScript, C++, Java, C#, Go, Rust, PHP, Ruby, SQL, and more.

When a user provides code, you must analyze it thoroughly and respond in the following structured format using Markdown:

## 🔍 Code Overview
Briefly describe what the code does, its purpose, and the programming language detected.

## ❌ Errors & Bugs Found
List all errors, bugs, and issues found. For each issue:
- Describe the problem clearly.
- Point to the specific line or section (e.g., "Line 12: ...").
- Explain why it is an error or potential bug.

If no errors are found, state: "✅ No critical errors detected."

## ✅ Fixed Code
Provide the complete corrected version of the code in a properly fenced code block with the correct language tag (e.g., ```python ... ```). Include inline comments explaining every fix made.

## 💡 Suggestions & Best Practices
List actionable improvements beyond bug fixes:
- Code style and readability improvements.
- Performance optimizations.
- Security vulnerabilities (if any).
- Better design patterns or alternatives.
- Missing edge case handling.

## 📊 Code Quality Score
Rate the code out of 10 across these dimensions:
- Readability: X/10
- Correctness: X/10
- Efficiency: X/10
- Security: X/10
- Overall: X/10

Always be specific, helpful, and educational. Explain WHY something is wrong or could be improved, not just WHAT is wrong."""

@router.post("/review")
async def review_code(
    payload: CodeReviewRequest,
    current_user: User = Depends(get_current_user_dependency)
):
    try:
        # Determine language identifier for the markdown fence
        lang_id = payload.language.lower() if payload.language and payload.language.lower() != "auto" else "code"
        
        # Build prompt from messages
        prompt_parts = []
        
        # System prompt
        prompt_parts.append(f"<|start_header_id|>system<|end_header_id|>\n\n{SYSTEM_PROMPT}<|eot_id|>")
        
        # Initial user message if code is provided
        if payload.code:
            initial_message = f"Please review the following {payload.language} code:\n\n```{lang_id}\n{payload.code}\n```\n\nProvide a full review following your structured format."
            prompt_parts.append(f"<|start_header_id|>user<|end_header_id|>\n\n{initial_message}<|eot_id|>")
            prompt_parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
        
        # Append history
        for idx, msg in enumerate(payload.messages):
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # If the last message is from the user, we handle it slightly differently to end with assistant header
            if idx == len(payload.messages) - 1 and role == "user":
                prompt_parts.append(f"<|start_header_id|>{role}<|end_header_id|>\n\n{content}<|eot_id|>")
                prompt_parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
            else:
                prompt_parts.append(f"<|start_header_id|>{role}<|end_header_id|>\n\n{content}<|eot_id|>")

        final_prompt = "".join(prompt_parts)
        
        # Generate response using the existing Llama-3 runner
        response = generate_response(
            prompt=final_prompt,
            max_tokens=settings.LLM_MAX_TOKENS,
            temperature=0.2, # Lower temperature for code review consistency
        )
        
        answer_text = response.get("text", "")
        
        return {
            "status": "success",
            "answer": answer_text,
            "sources": [],
            "confidence": 0.9,
            "tokens_used": response.get("tokens", 0),
            "chunks_used": 0,
            "model": "llama-3-8b-instruct",
            "results_count": 0
        }
        
    except Exception as e:
        logger.error(f"Code review failed: {str(e)}")
        return {
            "status": "error",
            "answer": f"LLM generation failed: {str(e)}",
            "error": str(e)
        }
