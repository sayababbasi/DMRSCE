# 13 -- Study Module (Flashcards, Quiz, Concept Map)

## Overview
The Study module generates interactive learning materials from uploaded PDFs or processed YouTube videos using the local Llama 3.1 8B LLM.

---

## Flashcard System

### What are Flashcards?
Digital Q&A cards: front=question, back=answer. User reviews and marks each as correct/incorrect.

### Generation
POST /api/study/flashcards/generate
- Source text: first 5 chunks from PDF or YouTube (max 3000 chars)
- LLM prompt: Llama 3.1 instructed to output ONLY a JSON array of {front, back} objects
- JSON extraction: try direct parse, fallback to regex for [...] pattern
- Saved to study_flashcards table with box_level=1

### Spaced Repetition (Leitner System)
The Leitner system is a scientifically proven method to optimize memory retention.

Boxes 1-5 with review intervals:
- Box 1: 1 day (new/failed cards)
- Box 2: 3 days
- Box 3: 7 days (1 week)
- Box 4: 14 days (2 weeks)
- Box 5: 30 days (1 month)

When correct: card.box_level = min(current + 1, 5) -> next_review pushed further out
When wrong: card.box_level = 1 -> review again in 1 day

Why this works: Reviewing information just as you're about to forget it strengthens the memory trace most efficiently (spacing effect).

### Review Endpoint
POST /api/study/flashcards/{card_id}/review
Body: {correct: true/false}
Updates: times_reviewed++, times_correct++ (if correct), box_level, next_review

### Get Due Cards
GET /api/study/flashcards?due_only=true
- Filters: next_review <= now()
- Ordered by next_review ASC (most overdue first)

---

## Quiz System

### What is the Quiz System?
Multiple-choice questions (MCQ) with 4 options each, organized into sessions.

### Session Architecture
- QuizSession: has id (UUID), user_id, difficulty, total_questions, correct_answers, score, completed_at
- QuizQuestion: belongs to session, has question_text, options (JSONB array of 4 strings), correct_index (0-3), user_answer, is_correct, explanation

### Generation
POST /api/study/quiz/start
- StudyGenerator.generate_quiz() creates JSON array of MCQ objects
- Questions saved to DB with user_answer=null initially
- Session created with total_questions set

### Adaptive Difficulty
When difficulty="adaptive":
1. Load all past QuizQuestion records for this user+source
2. Calculate ratio = correct_answers / total_answers
3. If ratio >= 0.8: difficulty="hard", LLM told to generate harder questions requiring deep analysis
4. If ratio >= 0.5: difficulty="medium"
5. If ratio < 0.5: difficulty="easy", LLM told to generate easier questions with clear answers

### Answering Questions
POST /api/study/quiz/{session_id}/answer
- Checks answer_index == correct_index -> is_correct
- Updates correct_answers count
- Recalculates score = (correct_answers / answered_count) * 100
- Sets completed_at if all questions answered

### Results
GET /api/study/quiz/{session_id}/results
- Returns full session with all questions, user answers, correct answers, explanations

---

## Concept Map System

### What is a Concept Map?
A visual graph showing key concepts from the content and how they relate to each other.

### Generation
POST /api/study/concept-map (implied endpoint via workspace/study)
- StudyGenerator.generate_concept_map() prompts LLM for:
  - nodes: [{id: 'n1', label: 'Machine Learning', description: '...'}]
  - edges: [{source: 'n1', target: 'n2', label: 'uses'}]
- Target: 5-12 nodes, appropriate edges
- Saved to concept_nodes and concept_edges tables

### Frontend Rendering
- @xyflow/react (React Flow) library renders the graph
- Nodes displayed as styled boxes
- Edges as arrows with relationship labels
- Interactive: draggable nodes, pan/zoom

---

## Study Analytics
GET /api/study/analytics
Returns:
- Flashcard stats: total_cards, total_reviews, total_correct, accuracy%, due_cards, box_distribution {box_1:N, ..., box_5:N}
- Quiz stats: total_quizzes, avg_score

---

## Why LLM for Study Generation?
Alternative approaches:
- Rule-based: Extract keywords, generate fill-in-the-blank questions. Simple but low quality.
- Template-based: "What is X?" questions. Repetitive and boring.
- LLM: Understands context, generates diverse question types, provides explanations, can adapt difficulty. Higher quality but slower.

We chose LLM for quality despite the inference time trade-off.

---

## JSON Extraction Strategy
LLMs sometimes add preamble ("Here are the flashcards:") before JSON.
_extract_json() strategy:
1. Try json.loads(text) directly
2. If fails: regex search for [...] pattern (JSON array)
3. If fails: regex search for {...} pattern (JSON object)
4. If all fail: return None -> log warning -> return empty list

This makes the system robust to LLM formatting variations.
