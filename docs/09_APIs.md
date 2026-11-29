# 09 — API Documentation

## Base URL
- Development: `http://localhost:8000`
- API Docs (Swagger): `http://localhost:8000/docs`

## Authentication
All protected routes require: `Authorization: Bearer <JWT_TOKEN>`

---

## Auth APIs (`/api/auth`)

### POST `/api/auth/signup`
Register a new user account.

**Request Body:**
```json
{
  "username": "john",
  "email": "john@example.com",
  "password": "securepass123"
}
```

**Response (200):**
```json
{
  "message": "User registered successfully",
  "username": "john",
  "email": "john@example.com"
}
```

**Validation:**
- Username and email must be unique
- Password max 72 bytes (bcrypt limit)
- Email must be valid format (EmailStr)

**Error Responses:**
- 400: Username already registered
- 400: Email already registered
- 400: Password too long

---

### POST `/api/auth/login`
Login and receive JWT token.

**Request Body:**
```json
{ "username": "john", "password": "securepass123" }
```

**Response (200):**
```json
{ "access_token": "eyJ...", "token_type": "bearer" }
```

**Internal Flow:**
1. Query user by username
2. Verify password with bcrypt
3. Create JWT with `sub=username`, `user_id`, `iat`, `exp`
4. Return token in response body (frontend saves to cookie)

**Token Expiry:** 1440 minutes (24 hours) by default

---

### GET `/api/auth/me`
Get current authenticated user info.

**Headers:** `Authorization: Bearer <token>`

**Response (200):**
```json
{
  "username": "john",
  "email": "john@example.com",
  "id": 1,
  "is_active": true,
  "is_admin": false
}
```

---

### POST `/api/auth/logout`
Logout (client-side — clears cookies).

**Response:** `{"message": "Logged out successfully"}`

---

## PDF APIs (`/api/pdf`)

### POST `/api/pdf/upload`
Upload and process a PDF file.

**Content-Type:** `multipart/form-data`
**Body:** `file: <PDF file>`

**Response (200):**
```json
{
  "filename": "research.pdf",
  "status": "completed",
  "total_chunks": 47,
  "total_pages": 12,
  "message": "PDF processed successfully",
  "document_id": 3,
  "processing_time": 12.4
}
```

**Internal Pipeline:**
1. Validate file is PDF
2. Check for existing PDF (delete if exists → overwrite)
3. Save file to `uploads/` directory
4. Create DB record with status="processing"
5. Parse PDF with PyMuPDF → extract text per page
6. Chunk text (500 tokens, 50 overlap)
7. Generate embeddings (paraphrase-multilingual-MiniLM)
8. Store chunks in Qdrant `pdf_documents` collection
9. Store chunk metadata in PostgreSQL `pdf_chunks`
10. Update PDF record → status="completed"

---

### POST `/api/pdf/ask`
Ask a question about a PDF using RAG.

**Request Body:**
```json
{
  "question": "What are the key contributions?",
  "filename": "research.pdf",
  "document_id": 3,
  "top_k": 5,
  "chat_history": []
}
```

**Response (200):**
```json
{
  "answer": "The key contributions include... [Excerpt 1]",
  "sources": [
    {"text": "...", "similarity": 0.87, "chunk_index": 4}
  ],
  "confidence": 0.87,
  "total_sources": 5,
  "processing_time": 3.2
}
```

**Internal Flow:**
1. Generate query embedding
2. HyDE: Generate hypothetical answer → embed
3. Dense search in Qdrant (cosine similarity)
4. BM25 sparse search on DB chunks
5. Reciprocal Rank Fusion (RRF) to merge results
6. Cross-encoder reranking (ms-marco-MiniLM)
7. Context compression
8. Format prompt with context + chat history
9. LLM generates answer (Llama 3.1 8B)
10. Log to `query_logs` and `evaluation_logs`

---

### GET `/api/pdf/list`
List all PDFs for the current user.

**Response:** Array of PDF document objects with id, filename, status, total_pages, etc.

---

### GET `/api/pdf/{pdf_id}`
Get details of a specific PDF.

---

### DELETE `/api/pdf/{pdf_id}`
Delete a PDF and all associated data (chunks in DB and Qdrant vectors).

---

## YouTube APIs (`/api/youtube`)

### POST `/api/youtube/process`
Download and process a YouTube video for Q&A.

**Request Body:**
```json
{
  "url": "https://youtube.com/watch?v=dQw4w9WgXcQ",
  "force": false
}
```

**Response (200):**
```json
{
  "status": "success",
  "video_id": "dQw4w9WgXcQ",
  "title": "Never Gonna Give You Up",
  "duration": 213,
  "total_chunks": 28,
  "message": "Video processed and indexed successfully"
}
```

**Internal Pipeline:**
1. Extract YouTube video ID from URL (regex patterns)
2. Check if already processed (`is_indexed=True`) → return cached if `force=False`
3. Download audio via yt-dlp → MP3
4. Convert to WAV (16kHz mono) via FFmpeg
5. Run Whisper ASR in thread pool executor with timeout
6. Store Whisper segments in `youtube_transcripts`
7. Chunk transcript segments (overlapping windows)
8. Generate embeddings for each chunk
9. Store in Qdrant `youtube_transcripts` collection
10. Update `youtube_videos.is_indexed = True`

**Note:** This can take 5-60+ minutes for long videos.

---

### POST `/api/youtube/qa`
Ask a question about a processed YouTube video.

**Request Body:**
```json
{
  "query": "What is machine learning?",
  "youtube_video_id": "dQw4w9WgXcQ",
  "include_sources": true,
  "save_history": true,
  "use_llm": true,
  "chat_history": []
}
```

**Response (200):**
```json
{
  "answer": "Machine learning is... [Excerpt 1]",
  "sources": [
    {
      "text": "...",
      "start_time": 42.3,
      "end_time": 68.1,
      "timestamp": "00:00:42"
    }
  ],
  "video_title": "ML Basics",
  "confidence": 0.83
}
```

---

### POST `/api/youtube/summarize`
Generate a summary of a YouTube video.

**Request Body:**
```json
{
  "youtube_video_id": "dQw4w9WgXcQ",
  "summary_type": "medium",
  "save_history": true,
  "use_sections": false,
  "force": false
}
```

**Summary Types:** `short` (200-300 words), `medium` (500-800 words), `detailed` (1000+ words)

**Response:**
```json
{
  "summary": "This video covers...",
  "key_points": ["Point 1", "Point 2"],
  "summary_type": "medium",
  "video_title": "ML Basics"
}
```

---

### GET `/api/youtube/videos`
List all processed YouTube videos for the user.

---

### GET `/api/youtube/transcript/{video_id}`
Get the full transcript for a processed video.

---

## Speech APIs (`/api/speech`)

### POST `/api/speech/transcribe`
Transcribe an audio file to text using Whisper.

**Content-Type:** `multipart/form-data`
**Body:** `audio: <audio file>`

**Response:**
```json
{
  "status": "success",
  "text": "What is the capital of France?",
  "language": "en",
  "model_used": "base"
}
```

**Supported Formats:** WebM, WAV, MP3, OGG, M4A (anything FFmpeg can decode)

**Internal Flow:**
1. Save audio to temp directory
2. Convert to WAV (16kHz) via FFmpeg
3. Load Whisper base model
4. Transcribe with greedy decode (temperature=0, beam_size=1)
5. Return text + detected language

---

### POST `/api/speech/synthesize`
Convert text to speech using MeloTTS.

**Request Body:**
```json
{
  "text": "Hello world!",
  "language": "EN",
  "speaker_idx": 0,
  "speed": 1.0
}
```

**Response:** Audio file (WAV or MP3) binary blob

**Internal Flow:**
1. Validate text (max 1000 chars)
2. Load MeloTTS model (singleton)
3. Synthesize audio to temp WAV file
4. Detect format from file header
5. Return FileResponse

---

### GET `/api/speech/speakers`
Get available TTS speaker voices.

**Response:**
```json
{
  "speakers": [{"id": 0, "name": "EN-Default"}, ...],
  "count": 5,
  "is_multi_speaker": true
}
```

---

## Study APIs (`/api/study`)

### POST `/api/study/flashcards/generate`
Generate AI flashcards from content.

**Request Body:**
```json
{
  "source_type": "pdf",
  "source_id": 3,
  "count": 10
}
```

**Response:**
```json
{
  "flashcards": [
    {"id": 1, "front": "What is RAG?", "back": "Retrieval-Augmented Generation...", "box_level": 1}
  ],
  "count": 10
}
```

---

### GET `/api/study/flashcards`
List flashcards. Optional filters: `source_type`, `source_id`, `due_only=true`.

---

### POST `/api/study/flashcards/{card_id}/review`
Record a flashcard review result (for Leitner spaced repetition).

**Request Body:** `{"correct": true}`

**Leitner Logic:**
- Correct: `box_level = min(box_level + 1, 5)` → next_review pushed further out
- Incorrect: `box_level = 1` → review again tomorrow

**Review Intervals:** Box 1=1 day, Box 2=3 days, Box 3=7 days, Box 4=14 days, Box 5=30 days

---

### POST `/api/study/quiz/start`
Start an adaptive MCQ quiz session.

**Request Body:**
```json
{
  "source_type": "youtube",
  "source_id": 5,
  "difficulty": "medium",
  "question_count": 5
}
```

**Difficulty Options:** `easy`, `medium`, `hard`, `adaptive`

**Adaptive Difficulty:** If past score >= 80% → hard; >= 50% → medium; < 50% → easy

---

### POST `/api/study/quiz/{session_id}/answer`
Submit an answer to a quiz question.

**Request Body:** `{"question_id": 3, "answer_index": 2}`

**Response:** `{"is_correct": true, "correct_index": 2, "explanation": "...", "score": 80.0}`

---

### GET `/api/study/quiz/{session_id}/results`
Get complete quiz results.

---

### GET `/api/study/analytics`
Get study performance statistics.

**Response:**
```json
{
  "flashcards": {
    "total_cards": 25,
    "total_reviews": 47,
    "accuracy": 72.3,
    "due_cards": 3,
    "box_distribution": {"box_1": 8, "box_2": 6, ...}
  },
  "quizzes": {
    "total_quizzes": 5,
    "avg_score": 78.4
  }
}
```

---

## Workspace APIs (`/api/workspaces`)

### POST `/api/workspaces/`
Create a new workspace.

**Request Body:** `{"name": "AI Research", "description": "My AI papers"}`

---

### GET `/api/workspaces/`
List all workspaces for the current user.

---

### POST `/api/workspaces/{workspace_id}/documents`
Add a PDF or video to a workspace.

**Request Body:** `{"pdf_id": 3}` or `{"video_id": 5}`

---

### POST `/api/workspaces/{workspace_id}/ask`
Ask a question across all documents in a workspace (unified RAG).

---

## Admin APIs (`/api/admin`)
Requires `is_admin=True` on user account.

### GET `/api/admin/dashboard`
Returns system-wide statistics: user count, document count, query count, model status.

---

## Analytics APIs (`/api/analytics`)

### GET `/api/analytics/metrics`
System performance metrics.

### GET `/api/analytics/latency`
Per-query latency breakdown (embedding, search, rerank, generation).

---

## Health Check

### GET `/health`
Simple health ping.

**Response:** `{"status": "ok"}`

---

## Error Response Format

All errors follow this format:
```json
{
  "detail": "Error message here"
}
```

**Common HTTP Status Codes:**
| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad request / validation error |
| 401 | Unauthorized (missing/invalid token) |
| 404 | Resource not found |
| 500 | Internal server error |
