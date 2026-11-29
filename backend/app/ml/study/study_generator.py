import json
import re
import logging
from typing import List, Dict, Optional, Any

from app.ml.llm.llama_runner import get_llama_model

logger = logging.getLogger(__name__)


class StudyGenerator:
    """Unified LLM-powered content generator for study aids."""

    def __init__(self):
        self.llm = get_llama_model()

    def _call_llm(self, prompt: str, max_tokens: int = 2048) -> str:
        """Call the LLM and return raw text."""
        try:
            response: Any = self.llm(prompt, max_tokens=max_tokens, temperature=0.7)  # type: ignore
            return response['choices'][0]['text'].strip()
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return ""

    def _extract_json(self, text: str) -> Optional[Any]:
        """Extract JSON from LLM output, handling common formatting issues."""
        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try to find JSON array or object in the text
        patterns = [
            r'\[[\s\S]*\]',  # JSON array
            r'\{[\s\S]*\}',  # JSON object
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    continue
        return None

    def generate_flashcards(self, chunks: List[str], count: int = 10) -> List[Dict]:
        """Generate flashcard pairs from text chunks."""
        combined = "\n\n".join(chunks[:5])  # Limit context size
        truncated = combined[:3000]

        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert educator. Generate exactly {count} flashcards from the given text.
Output ONLY a valid JSON array. Each element must have "front" (question) and "back" (answer) keys.
Do not include any text before or after the JSON array.

Example output:
[{{"front": "What is X?", "back": "X is..."}}, {{"front": "Define Y", "back": "Y means..."}}]
<|eot_id|><|start_header_id|>user<|end_header_id|>
Text:
{truncated}
<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

        text = self._call_llm(prompt, max_tokens=2048)
        parsed = self._extract_json(text)

        if isinstance(parsed, list):
            valid = []
            for item in parsed:
                if isinstance(item, dict) and "front" in item and "back" in item:
                    valid.append({"front": str(item["front"]), "back": str(item["back"])})
            return valid[:count]

        logger.warning("Failed to parse flashcards JSON, returning empty list")
        return []

    def generate_quiz(
        self,
        chunks: List[str],
        difficulty: str = "medium",
        count: int = 5,
        history: Optional[List[Dict]] = None
    ) -> List[Dict]:
        """Generate MCQ questions with 4 options."""
        combined = "\n\n".join(chunks[:5])
        truncated = combined[:3000]

        # Build adaptive context
        adaptive_context = ""
        if difficulty == "adaptive" and history:
            correct = sum(1 for h in history if h.get("is_correct"))
            total = len(history)
            ratio = correct / max(total, 1)
            if ratio >= 0.8:
                adaptive_context = "The student is performing very well. Generate HARDER questions that require deep analysis and synthesis."
                difficulty = "hard"
            elif ratio >= 0.5:
                adaptive_context = "The student is doing moderately well. Generate MEDIUM difficulty questions."
                difficulty = "medium"
            else:
                adaptive_context = "The student is struggling. Generate EASIER questions with clear, direct answers. Include helpful hints."
                difficulty = "easy"

        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert quiz creator. Generate exactly {count} multiple-choice questions at {difficulty} difficulty from the given text.
{adaptive_context}

Output ONLY a valid JSON array. Each element must have:
- "question": the question text
- "options": array of exactly 4 answer choices
- "correct_index": index (0-3) of the correct answer
- "explanation": brief explanation of why the answer is correct

Do not include any text before or after the JSON array.

Example:
[{{"question": "What is X?", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "A is correct because..."}}]
<|eot_id|><|start_header_id|>user<|end_header_id|>
Text:
{truncated}
<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

        text = self._call_llm(prompt, max_tokens=2048)
        parsed = self._extract_json(text)

        if isinstance(parsed, list):
            valid = []
            for item in parsed:
                if (isinstance(item, dict) and "question" in item
                        and "options" in item and "correct_index" in item):
                    opts = item["options"]
                    if isinstance(opts, list) and len(opts) == 4:
                        ci = int(item["correct_index"])
                        if 0 <= ci <= 3:
                            valid.append({
                                "question": str(item["question"]),
                                "options": [str(o) for o in opts],
                                "correct_index": ci,
                                "explanation": str(item.get("explanation", "")),
                                "difficulty_level": difficulty
                            })
            return valid[:count]

        logger.warning("Failed to parse quiz JSON, returning empty list")
        return []

    def generate_concept_map(self, chunks: List[str]) -> Dict:
        """Extract key concepts and relationships as a graph."""
        combined = "\n\n".join(chunks[:5])
        truncated = combined[:3000]

        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at creating concept maps. Extract the key concepts and their relationships from the given text.

Output ONLY a valid JSON object with two keys:
- "nodes": array of objects with "id" (like "n1", "n2"), "label" (concept name), "description" (brief description)
- "edges": array of objects with "source" (node id), "target" (node id), "label" (relationship verb like "uses", "contains", "produces")

Generate between 5-12 nodes and appropriate edges connecting them.
Do not include any text before or after the JSON object.

Example:
{{"nodes": [{{"id": "n1", "label": "Neural Network", "description": "A computing system inspired by biological neural networks"}}], "edges": [{{"source": "n1", "target": "n2", "label": "contains"}}]}}
<|eot_id|><|start_header_id|>user<|end_header_id|>
Text:
{truncated}
<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

        text = self._call_llm(prompt, max_tokens=2048)
        parsed = self._extract_json(text)

        if isinstance(parsed, dict) and "nodes" in parsed and "edges" in parsed:
            nodes = []
            for n in parsed["nodes"]:
                if isinstance(n, dict) and "id" in n and "label" in n:
                    nodes.append({
                        "id": str(n["id"]),
                        "label": str(n["label"]),
                        "description": str(n.get("description", ""))
                    })
            edges = []
            for e in parsed["edges"]:
                if isinstance(e, dict) and "source" in e and "target" in e:
                    edges.append({
                        "source": str(e["source"]),
                        "target": str(e["target"]),
                        "label": str(e.get("label", "relates to"))
                    })
            return {"nodes": nodes, "edges": edges}

        logger.warning("Failed to parse concept map JSON, returning empty map")
        return {"nodes": [], "edges": []}
