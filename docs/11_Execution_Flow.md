# 11 — Execution Flow

## Application Startup

```
python main.py
       ↓
Load .env file (tries multiple encodings: utf-8, utf-8-sig, utf-16...)
       ↓
static_ffmpeg.add_paths() — makes FFmpeg available system-wide
       ↓
FastAPI app created with lifespan context manager
       ↓
LIFESPAN STARTUP:
  ├─ Connect to PostgreSQL
  ├─ Run migration: ALTER TABLE summary_logs ADD COLUMN IF NOT EXISTS key_points JSONB
  └─ Log "Application starting up..."
       ↓
CORS Middleware added (allows localhost:3000 + production domain)
       ↓
Routers registered:
  auth, yt_qa, speech, pdf_qa, summarize, admin, workspace, analytics, study, code
       ↓
Uvicorn starts: http://127.0.0.1:8000
       ↓
Application READY to accept requests
```

---

## Complete PDF Q&A Flow

```
USER: Uploads research.pdf and asks "What are the key contributions?"
       ↓
FRONTEND: POST /api/pdf/upload (multipart form)
       ↓
BACKEND: pdf_qa.py → upload_pdf()
  1. Validate file extension (.pdf only)
  2. Check if filename exists in DB (overwrite if yes)
  3. Save file to backend/uploads/research.pdf
  4. Create PDFDocument record (status="processing")
  5. PDFProcessor.process(file_path):
       a. PyMuPDF opens PDF
       b. Extract text page by page
       c. Chunk text (500 tokens, 50 overlap)
  6. get_embedder() → SentenceTransformer
  7. embedder.embed_chunks(chunks) → 384-dim vectors
  8. QdrantVectorStore.store_chunks(chunks, embeddings)
  9. Save PDFChunk records to PostgreSQL
  10. Update PDFDocument.status = "completed"
  11. Return: {filename, total_chunks, total_pages, document_id}
       ↓
FRONTEND: User sees "PDF uploaded" success
       ↓
USER: Types "What are the key contributions?"
       ↓
FRONTEND: POST /api/pdf/ask
  {question: "...", document_id: 3, top_k: 5}
       ↓
BACKEND: pdf_qa.py → ask_question()
  1. get_rag_engine().retrieve(query, document_id=3)

  RAG RETRIEVAL PIPELINE:
  ├─ HyDE: LLM generates hypothetical answer → embed
  ├─ embed query → 384-dim vector
  ├─ Dense search: Qdrant cosine similarity (top 50)
  ├─ Sparse search: BM25 on all PDF chunks (top 50)
  ├─ RRF: Merge dense + sparse with reciprocal rank fusion
  ├─ Cross-Encoder rerank (ms-marco-MiniLM): top 10
  ├─ Context compressor: Remove redundant text
  └─ Context optimizer: Stay within token limit

  2. Format prompt (prompt_templates.py):
     System: PDF_QA_SYSTEM_PROMPT
     Context: [Excerpt 1] text... [Excerpt 2] text...
     Question: What are the key contributions?

  3. LLM: generate_response() via llama_runner.py
     - Llama 3.1 8B GGUF (local, ~4.5GB)
     - Streams tokens from model
     - Stop at <|eot_id|>

  4. Log to query_logs + evaluation_logs
  5. Return: {answer, sources, confidence, processing_time}
       ↓
FRONTEND: Displays answer with source citations
```

---

## Complete YouTube Q&A Flow

```
USER: Pastes "https://youtube.com/watch?v=ABC123"
       ↓
FRONTEND: POST /api/youtube/process {url: "...", force: false}
       ↓
BACKEND: yt_qa.py → process_youtube_video()
  1. Extract video ID: "ABC123" (regex on URL)
  2. Check DB: is video already indexed?
     If YES + force=False → return cached response immediately
  3. yt_downloader.download_audio(url) via yt-dlp
     → Downloads best audio as MP3 to data/youtube/raw/
  4. get_video_info(url) → title, description, duration, views
  5. audio_extractor.extract_wav(mp3, wav_path, 16000Hz)
     → FFmpeg converts MP3 to WAV mono 16kHz
  6. Save YouTubeVideo record to DB
  7. Save YouTubeAudioFile records (raw MP3 + processed WAV)

  TRANSCRIPTION (runs in thread pool executor, up to 60min timeout):
  8. whisper_infer.transcribe(wav_path, db, video_id)
     - Load Whisper model (tiny/base from models/whisper/)
     - If long audio (>10min): chunk into 10min segments
     - For each chunk: model.transcribe() → segments
     - Merge chunks → unified segments list
     - Save YouTubeTranscript records (one per segment)

  CHUNKING + EMBEDDING:
  9. transcript_chunker.chunk_transcript(segments)
     - Merge segments into overlapping windows (strategy: sliding_window)
     - Create YouTubeTranscriptChunk records
  10. text_cleaner.clean_chunks(chunks) → remove filler words
  11. embedder.embed_chunks(chunks) → 384-dim vectors
  12. VectorStorageService.store_chunks(chunks, video_id)
      → Store in Qdrant youtube_transcripts collection
  13. Update is_transcribed=True, is_indexed=True
  14. Return: {status, title, total_chunks}
       ↓
FRONTEND: Shows "Video processed!"
       ↓
USER: Asks "What does the speaker say about neural networks?"
       ↓
FRONTEND: POST /api/youtube/qa
       ↓
BACKEND: Same RAG pipeline as PDF (but searching youtube_transcripts collection)
  → Returns answer with timestamps: "At 02:34, the speaker explains..."
```

---

## Complete Voice Query Flow

```
USER: Clicks mic button → speaks question
       ↓
FRONTEND: VoiceRecorder.tsx
  - MediaRecorder API records audio (WebM format)
  - User stops recording
       ↓
FRONTEND: POST /api/speech/transcribe (multipart audio file)
       ↓
BACKEND: speech.py → transcribe_audio()
  1. Save audio to temp dir
  2. FFmpeg: convert WebM → WAV (16kHz)
  3. Load Whisper base model
  4. model.transcribe(audio) → text + language
  5. Return: {text: "What is neural network?", language: "en"}
       ↓
FRONTEND: Fills the chat input with transcribed text
       ↓
USER: Reviews text, submits question
       ↓
SAME AS PDF/YouTube Q&A FLOW ABOVE
       ↓
AI returns answer text
       ↓
FRONTEND: VoicePlayer.tsx button visible
USER: Clicks "Listen" button
       ↓
FRONTEND: POST /api/speech/synthesize {text: answer, language: "EN"}
       ↓
BACKEND: speech.py → synthesize_speech()
  1. Load MeloTTS model (en_vctk)
  2. Synthesize audio → temp WAV file
  3. Return FileResponse (WAV binary)
       ↓
FRONTEND: Creates audio blob URL → plays in browser audio player
```

---

## Study Aids Flow (Flashcards)

```
USER: Clicks "Generate Flashcards" for a PDF
       ↓
FRONTEND: POST /api/study/flashcards/generate
  {source_type: "pdf", source_id: 3, count: 10}
       ↓
BACKEND: study.py → generate_flashcards()
  1. _get_chunks_text("pdf", 3) → get all PDFChunk texts from DB
  2. StudyGenerator().generate_flashcards(chunks, count=10)
     a. Combine first 5 chunks (max 3000 chars)
     b. Format Llama 3.1 prompt:
        "Generate 10 flashcards as JSON array..."
     c. LLM generates JSON output
     d. Extract JSON from output (with fallback regex)
     e. Validate each card has "front" and "back"
  3. Save StudyFlashcard records to DB (box_level=1)
  4. Return: {flashcards: [...], count: 10}
       ↓
USER: Reviews flashcards → clicks Correct/Incorrect
       ↓
FRONTEND: POST /api/study/flashcards/{id}/review {correct: true}
       ↓
BACKEND: _leitner_next_review(box_level)
  - Correct → box_level++ (max 5), next_review += interval
  - Wrong → box_level = 1, next_review = tomorrow
```

---

## Request-Response Lifecycle Diagram

```
Browser                 Frontend                 Backend                  AI/DB
  │                        │                        │                       │
  │── clicks "Ask" ───────>│                        │                       │
  │                        │── POST /api/pdf/ask ──>│                       │
  │                        │                        │── embed query ────────>│ Sentence-Transformer
  │                        │                        │<── 384-dim vector ─────│
  │                        │                        │── Qdrant search ──────>│ Qdrant
  │                        │                        │<── top 50 chunks ──────│
  │                        │                        │── BM25 search ────────>│ In-memory
  │                        │                        │<── top 50 chunks ──────│
  │                        │                        │── RRF fusion           │
  │                        │                        │── CrossEncoder ───────>│ ms-marco model
  │                        │                        │<── reranked chunks ─── │
  │                        │                        │── LLM generate ───────>│ Llama 3.1 8B
  │                        │                        │<── answer text ────────│
  │                        │                        │── save to DB ─────────>│ PostgreSQL
  │                        │<── {answer, sources} ──│                       │
  │<── display answer ─────│                        │                       │
```

---

## Model Loading Strategy

All ML models use the **Singleton pattern** to avoid loading multiple times:

```python
# embedder.py
_embedder_instance = None

def get_embedder():
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = Embedder()
    return _embedder_instance
```

Same pattern for:
- `get_llama_model()` — Llama 3.1
- `get_rag_engine()` — RAG retrieval engine
- `get_qa_chain()` — Q&A chain
- `get_melo_tts()` — MeloTTS

**Thread Safety:** Llama model uses `threading.Lock()` to prevent concurrent access during generation.
