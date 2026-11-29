---
title: "DM-RSCE — Complete Viva Preparation Documentation"
author: "Final Year Project"
date: "2026-07-14"
---

# DM-RSCE Complete Viva Preparation Documentation

> **Dynamic Multi-Modal Research Synthesis and Content Enrichment**

This document consolidates all project documentation for viva preparation.

---

## Table of Contents

1. Project Overview
2. Architecture
3. Folder Structure
4. Function Reference
5. Database Documentation
6. API Documentation
7. Authentication & Security
8. Execution Flows
9. ML Models
10. Study Module
11. RAG Pipeline Deep Dive
12. Frontend Documentation
13. Viva Q&A (110+ Questions)
14. Speech Module
15. Quick Revision Notes
16. One-Page Cheat Sheet

---

# 00 — Project Overview

## Project Name
**DM-RSCE** — *Dynamic Multi-Modal Research Synthesis and Content Enrichment*

---

## Purpose (One Line)
DM-RSCE is an AI-powered, fully offline research assistant that lets users chat with PDFs and YouTube videos using local Large Language Models (LLMs), generate summaries, create study aids, and interact via voice — all without sending data to any external cloud service.

---

## Problem Statement

Students, researchers, and professionals face several challenges:
1. **Information overload** — PDFs and lecture videos contain vast knowledge that takes hours to read/watch.
2. **No intelligent search** — Traditional keyword search misses semantic meaning.
3. **Privacy concerns** — Cloud AI tools (ChatGPT, Gemini) send documents to external servers.
4. **Passive learning** — No interactive tools to test understanding of uploaded content.
5. **Accessibility barriers** — Multilingual content (English/Urdu) is hard to process uniformly.

---

## Objectives

| # | Objective |
|---|-----------|
| 1 | Build a Retrieval-Augmented Generation (RAG) pipeline for PDF and YouTube content |
| 2 | Run Llama 3.1 8B locally (GGUF format) for completely private inference |
| 3 | Implement Whisper ASR for YouTube audio transcription |
| 4 | Implement MeloTTS for text-to-speech output |
| 5 | Build hybrid search (dense vector + BM25 sparse) for better retrieval |
| 6 | Add study aids — flashcards (Leitner system), MCQ quizzes, concept maps |
| 7 | Provide a workspace system to group documents and videos together |
| 8 | Expose everything through a clean Next.js frontend |

---

## Features at a Glance

| Feature | Description |
|---------|-------------|
| PDF Q&A | Upload any PDF, ask natural language questions |
| YouTube Q&A | Paste a YouTube URL, get transcription + Q&A |
| Summarization | Short / Medium / Detailed summaries with key points |
| Study Aids | Flashcards (Spaced Repetition), MCQ Quiz, Concept Maps |
| Speech-to-Text | Record audio query, transcribed by Whisper |
| Text-to-Speech | Listen to AI answers via MeloTTS |
| Workspaces | Group multiple PDFs + videos for unified Q&A |
| Authentication | JWT-based user auth (signup, login, logout) |
| Admin Dashboard | System-wide analytics and user management |
| Privacy-First | All AI models run locally; no cloud API calls |

---

## Technologies Used

### Backend
| Technology | Version | Purpose |
|-----------|---------|---------|
| Python | 3.10+ | Core language |
| FastAPI | 0.115.5 | REST API framework |
| SQLAlchemy | 2.0.36 | ORM for PostgreSQL |
| PostgreSQL | 15+ | Relational database |
| Qdrant | 1.12.1 | Vector database |
| Llama-cpp-python | 0.2.90 | Local LLM inference (GGUF) |
| OpenAI Whisper | latest | Audio transcription (ASR) |
| Sentence-Transformers | 3.1.1 | Text embeddings |
| MeloTTS | latest | Text-to-speech |
| yt-dlp | 2024.12+ | YouTube audio download |
| PyMuPDF | 1.24.10 | PDF parsing |
| rank-bm25 | latest | BM25 lexical search |
| python-jose | 3.3.0 | JWT token handling |
| passlib + bcrypt | 1.7.4 | Password hashing |

### Frontend
| Technology | Version | Purpose |
|-----------|---------|---------|
| Next.js | 15.0 | React-based web framework |
| TypeScript | 5.3.3 | Type-safe JavaScript |
| Tailwind CSS | 3.3.6 | Utility-first styling |
| Axios | 1.6.2 | HTTP client |
| Framer Motion | 10.16 | Animations |
| Zustand | 4.4.7 | Client state management |

---

## Key Design Decisions

| Decision | Reason |
|----------|--------|
| Local LLM (GGUF) | Privacy — user data never leaves the machine |
| Qdrant vector DB | Fast approximate nearest neighbor search for embeddings |
| PostgreSQL | Reliable relational storage for users, history, sessions |
| Hybrid Search (BM25 + Dense) | BM25 catches exact keyword matches; dense catches semantic meaning — combined gives best recall |
| HyDE | Transforms short user query into a full hypothetical answer for better embedding match |
| Cross-Encoder Reranking | More accurate scoring than bi-encoder after initial retrieval |
| Leitner System | Scientifically proven spaced repetition for memory retention |
| JWT (not sessions) | Stateless authentication — scalable, no server-side session store needed |
| FastAPI | Async support, automatic OpenAPI docs, Pydantic validation |
| Next.js App Router | Server-side rendering, file-based routing, TypeScript by default |



---


# 01 -- Architecture

## High-Level Architecture

DM-RSCE follows a 3-tier architecture:

**Tier 1: Frontend (Next.js 15)**
- User interface at localhost:3000
- TypeScript + Tailwind CSS
- Communicates via REST API with Bearer JWT token

**Tier 2: Backend (FastAPI)**
- API server at localhost:8000
- Route handlers (controllers), ML service layer, DB access layer
- Handles auth, PDF, YouTube, speech, study, workspace APIs

**Tier 3: Data (PostgreSQL + Qdrant)**
- PostgreSQL: relational data (users, documents, history, study aids)
- Qdrant: vector database for semantic similarity search

## Backend Module Structure

- app/api/ = HTTP route handlers (auth, pdf_qa, yt_qa, speech, study, workspace)
- app/core/ = config.py (all settings), utils.py (logger)
- app/db/ = models.py (ORM), postgres.py (engine), qdrant_client.py, crud_pdf.py
- app/ml/embeddings/ = embedder.py (SentenceTransformer singleton)
- app/ml/llm/ = llama_runner.py (Llama 3.1 GGUF), prompt_templates.py, qa_chain.py, summarization_engine.py
- app/ml/rag/ = retrieval_engine.py (main RAG pipeline), hybrid_search.py (BM25+RRF), cross_reranker.py, hyde.py, compressor.py
- app/ml/pdf/ = pdf_parser.py, chunker.py, pdf_pipeline.py
- app/ml/youtube/ = yt_downloader.py, audio_extractor.py, yt_pipeline.py, transcript_chunker.py, text_cleaner.py, vector_storage.py
- app/ml/speech/ = whisper_infer.py, tts_melo.py
- app/ml/study/ = study_generator.py

## Frontend Module Structure

- app/page.tsx = Landing page
- app/auth/ = Login + Signup pages
- app/dashboard/ = Main dashboard
- components/layout/ = DashboardLayout, Sidebar
- components/chat/ = ChatInterface
- components/pdf/ = PDFUpload, PDFList
- components/youtube/ = YouTubeProcessor, YouTubeList, TranscriptModal, SummaryModal
- components/voice/ = VoiceRecorder, VoicePlayer
- contexts/AppContext.tsx = Global auth + chat state
- services/api.ts = Axios instance + all API call functions
- services/auth.ts = Token management helpers

## RAG Pipeline (8 Steps)

1. HyDE: LLM generates hypothetical answer -> embed it
2. Embed query with SentenceTransformer (384-dim)
3. Dense search: Qdrant cosine similarity (top 50)
4. Sparse search: BM25Okapi on DB chunks (top 50)
5. RRF fusion: merge dense+sparse (top 20)
6. Neural rerank: CrossEncoder ms-marco (top 10)
7. Context compression: remove redundant sentences
8. Context optimization: stay within token limit

## Model Singleton Pattern

All ML models use singleton to load once and reuse:
- get_embedder() -> Embedder (paraphrase-multilingual-MiniLM-L12-v2)
- get_llama_model() -> Llama (Llama 3.1 8B GGUF, thread-safe with Lock)
- get_rag_engine() -> RAGRetrievalEngine
- get_melo_tts() -> MeloTTS (VCTK multi-speaker)
- NeuralReranker() -> CrossEncoder (ms-marco-MiniLM-L-6-v2)



---


# 02 -- Folder Structure and File Explanations

## Root Level
DMRSCE-main/
- backend/          FastAPI Python backend (see below)
- frontend/         Next.js TypeScript frontend (see below)
- models/           Downloaded AI model weights (not in git, user provides)
- data/             Runtime data (uploaded files, audio downloads)
- docs/             This documentation
- deployment/       Docker/deployment configs
- docker-compose.yml  Full stack docker configuration
- .env.example      Template for environment variables
- README.md         Project description

---

## Backend Folder Structure

backend/
- main.py               Application entry point: FastAPI app, CORS, router registration, lifespan
- requirements.txt      Python dependencies list
- .env                  Environment variables (not in git)
- app/
  - api/               HTTP route handlers (one file per feature)
    - auth.py           Authentication: signup, login, logout, me, JWT logic
    - yt_qa.py          YouTube: process URL, Q&A, summarize (1876 lines - most complex)
    - pdf_qa.py         PDF: upload, ask, list, delete
    - speech.py         Speech: transcribe audio, synthesize TTS, get speakers
    - study.py          Study aids: flashcards, quiz, concept map, analytics
    - workspace.py      Workspaces: create, list, add documents, unified Q&A
    - summarize.py      Summary generation for PDFs
    - admin.py          Admin dashboard (requires is_admin=True)
    - analytics.py      System metrics and latency data
    - code.py           Code review with LLM
  - core/             Shared utilities used across entire app
    - config.py         Settings class (all env vars with defaults), get_settings() singleton
    - utils.py          get_logger() factory using loguru
  - db/               Database access layer
    - postgres.py       SQLAlchemy engine setup, get_db() dependency, SessionLocal
    - models.py         All SQLAlchemy ORM table definitions (complete schema)
    - qdrant_client.py  QdrantVectorStore class (store, search, delete vectors)
    - crud_pdf.py       PDF-specific CRUD operations (get_by_filename, create, etc.)
  - ml/               Machine Learning service layer
    - embeddings/
      - embedder.py     Embedder class + get_embedder() singleton (SentenceTransformer)
    - llm/
      - llama_runner.py     Llama 3.1 model loader + generate_response() singleton
      - prompt_templates.py PromptTemplates class (YouTube QA, PDF QA, Summary system prompts + format methods)
      - qa_chain.py         QAChain class orchestrating retrieval + LLM generation
      - summarization_engine.py  SummarizationEngine class
      - query_agent.py      QueryAgent for routing questions to right pipeline
    - rag/
      - retrieval_engine.py  RAGRetrievalEngine (main 8-step pipeline), QueryProcessor, Reranker, ContextOptimizer
      - hybrid_search.py     BM25Indexer class + reciprocal_rank_fusion() function
      - cross_reranker.py    NeuralReranker class (CrossEncoder ms-marco)
      - hyde.py              HyDEGenerator class
      - compressor.py        ContextCompressor class
      - evaluator.py         RAGEvaluator class (faithfulness, relevance, precision, recall metrics)
    - pdf/
      - pdf_parser.py    PDF text extraction via PyMuPDF
      - chunker.py       Text chunking with sliding window
      - pdf_pipeline.py  PDFProcessor class (orchestrates parse + chunk + embed + store)
    - youtube/
      - yt_downloader.py     download_audio() via yt-dlp, get_video_info()
      - audio_extractor.py   extract_wav() via FFmpeg, check_audio_quality()
      - yt_pipeline.py       process_video() orchestration, _extract_youtube_id() regex
      - transcript_chunker.py chunk_transcript() - merge Whisper segments into overlapping windows
      - text_cleaner.py      clean_chunks(), clean_text() - remove filler words
      - vector_storage.py    VectorStorageService - YouTube-specific Qdrant operations
      - retrieval_service.py RetrievalService - YouTube retrieval helper
    - speech/
      - whisper_infer.py  transcribe() function (load Whisper + run ASR + save segments)
      - tts_melo.py       MeloTTSEngine class + get_melo_tts() singleton
    - study/
      - study_generator.py  StudyGenerator class (flashcards, quiz, concept map via LLM)

---

## Frontend Folder Structure

frontend/
- package.json        Dependencies and scripts
- tsconfig.json       TypeScript configuration
- tailwind.config.js  Tailwind CSS configuration
- next.config.js      Next.js configuration (API proxy rewrites)
- app/               Next.js App Router pages
  - layout.tsx        Root layout (wraps app with AppProvider context)
  - page.tsx          Landing page (/)
  - globals.css       Global CSS styles and Tailwind base
  - auth/
    - login/page.tsx  Login form (/auth/login)
    - signup/page.tsx Signup form (/auth/signup)
  - dashboard/
    - page.tsx        Main dashboard (/dashboard)
- components/
  - layout/
    - DashboardLayout.tsx   Sidebar + main content wrapper
    - Sidebar.tsx           Navigation sidebar with document lists
  - chat/
    - ChatInterface.tsx     Chat UI (messages + input + voice buttons)
  - pdf/
    - PDFUpload.tsx         Drag-drop PDF upload with progress
    - PDFList.tsx           List of uploaded PDFs with actions
  - youtube/
    - YouTubeProcessor.tsx  URL input, processing status, cancel button
    - YouTubeList.tsx       List of processed videos
    - TranscriptModal.tsx   Full transcript viewer modal
    - SummaryModal.tsx      Summary viewer modal
    - SummaryTypeModal.tsx  Modal to select summary type (short/medium/detailed)
  - voice/
    - VoiceRecorder.tsx     MediaRecorder API microphone recording
    - VoicePlayer.tsx       Audio blob URL player for TTS output
  - ui/               Shared UI components (buttons, inputs, modals, etc.)
- contexts/
  - AppContext.tsx     Global state provider (auth, chat, history, processing)
- services/
  - api.ts            Axios instance + all typed API call functions
  - auth.ts           Token storage helpers (getToken, logout)
- lib/
  - utils.ts          Shared utility functions

---

## Models Folder (Not in Git)

models/
- llama3/
  - Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf   Local LLM (~4.5GB)
- whisper/
  - base.pt   Whisper base model (74M params)
  - tiny.pt   Whisper tiny model (39M params, fallback)
- embeddings/
  - paraphrase-multilingual-MiniLM-L12-v2/   SentenceTransformer model (~120MB)
- reranker/
  - ms-marco-MiniLM-L-6-v2/   CrossEncoder model (~22MB)
- tts/
  - [MeloTTS VCTK model files]

---

## Data Folder (Runtime)

data/
- youtube/
  - raw/       Downloaded MP3 audio files from YouTube
  - processed/ Converted WAV audio files (16kHz mono)
- uploads/     Uploaded PDF files
  - temp/
    - speech/  Temporary audio files for speech features



---


# 04 — Function Reference

## backend/main.py

### lifespan(app)
- Purpose: FastAPI async context manager for startup/shutdown lifecycle
- Startup: Runs DB migration (ADD COLUMN IF NOT EXISTS key_points JSONB on summary_logs)
- Shutdown: Calls _shutdown_transcription_executor() to cleanly stop thread pool
- Pattern: asynccontextmanager

### custom_openapi()
- Purpose: Customizes Swagger UI to add Bearer auth button
- Adds BearerAuth security scheme to OpenAPI schema
- Marks protected paths with {security: [{BearerAuth: []}]}
- Cached in app.openapi_schema to run only once

### healthcheck()
- URL: GET /health
- Returns: {"status": "ok"}
- Purpose: Simple liveness probe for monitoring systems

---

## backend/app/api/auth.py

### verify_password(plain_password, hashed_password)
- Uses: pwd_context.verify() (passlib bcrypt)
- Returns: bool (True if password matches)

### get_password_hash(password)
- Validates password not empty, not > 72 bytes (bcrypt limit)
- Uses: pwd_context.hash() (bcrypt with auto-generated salt)
- Returns: hashed string like "$..."

### signup(payload, db)
- POST /api/auth/signup
- Checks username uniqueness, email uniqueness
- Calls get_password_hash(), creates User record
- Returns: {message, username, email}

### login(payload, db)
- POST /api/auth/login
- Queries user by username, verifies password with bcrypt
- Creates JWT: {sub, user_id, iat, exp}
- Returns: {access_token, token_type}

### decode_token(token)
- Strips whitespace from token
- jose.jwt.decode() with verify_exp=True, leeway=60s
- Raises HTTP 401 for: empty token, expired, invalid signature, JWTError
- Returns: payload dict {sub, user_id, iat, exp}

### get_current_user_dependency(request, credentials, db)
- FastAPI dependency function for all protected routes
- Priority 1: HTTPBearer credentials (Swagger UI)
- Priority 2: Authorization header from request
- Calls decode_token(), queries user by username, checks is_active
- Returns: User ORM object

---

## backend/app/ml/embeddings/embedder.py

### Embedder.__init__(model_name)
- Loads SentenceTransformer model (local path or HuggingFace cache)
- Memory optimization: torch.float32, use_safetensors=True
- Sets self.dimension = embedding output size (384)

### Embedder.embed_text(text)
- Input: single string
- Returns: numpy array of shape (384,)
- Returns zeros array for empty text

### Embedder.embed_batch(texts, batch_size=32)
- Input: list of strings
- Returns: numpy array of shape (N, 384)
- Calls model.encode() with batch_size and convert_to_numpy=True

### Embedder.embed_chunks(chunks, batch_size=32)
- Input: list of chunk dicts with "text" key
- Processes in mini-batches, calls gc.collect() after each
- Adds "embedding" and "embedding_dimension" keys to each chunk
- Returns enriched chunk list

### Embedder.calculate_similarity(embedding1, embedding2)
- Cosine similarity: dot(A,B) / (norm(A) * norm(B))
- Returns: float 0.0-1.0

### get_embedder(model_name=None)
- Singleton factory: creates Embedder only once
- Returns cached _embedder_instance

---

## backend/app/ml/llm/llama_runner.py

### _get_llama_model_path()
- Returns Path to models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf
- Creates directory if needed

### _load_llama_model()
- Thread-safe (uses _model_lock) - prevents double loading
- Checks GGUF file exists (downloads if LLM_OFFLINE_MODE=false)
- Loads Llama() with: n_ctx, n_threads, n_gpu_layers, use_mmap=True
- If memory error: retries with smaller context (1024, then 512)
- Sets _model_loaded = True on success

### get_llama_model()
- Returns _llama_model singleton (calls _load_llama_model if needed)

### format_llama_prompt(system_prompt, user_message, context)
- Formats using Llama 3.1 chat tokens:
  <|start_header_id|>system<|end_header_id|>{system}<|eot_id|>
  <|start_header_id|>user<|end_header_id|>{context+question}<|eot_id|>
  <|start_header_id|>assistant<|end_header_id|>

### generate_response(prompt, max_tokens=512, temperature=0.7, ...)
- Acquires _model_lock before calling model()
- stream=True: yields tokens progressively
- Collects tokens into generated_text
- Stops at <|eot_id|> or <|end_of_text|>
- Returns: {text, tokens_generated, finish_reason, model}

### estimate_tokens(text)
- Approximation: len(text) // 4 characters per token

### truncate_context(context, max_tokens)
- Estimates tokens, truncates to max_chars
- Tries to truncate at sentence boundary (last period)

### is_model_loaded()
- Returns bool: True if _llama_model is not None and _model_loaded

### unload_model()
- Deletes _llama_model, resets flags (for memory management)

---

## backend/app/ml/rag/retrieval_engine.py

### QueryProcessor.preprocess_query(query)
- Cleans text (lowercase, strip special chars)
- Extracts keywords (non-stop-words, len > 2)
- Extracts entities (capitalized phrases, numbers, timestamps)
- Detects intent: explanation/how_to/reasoning/temporal/location/person/general
- Classifies type: question/summary/list/search

### QueryProcessor.expand_query(query, max_expansions=3)
- Returns original + keyword-only version + question variant
- Used to search multiple query forms

### Reranker.rerank(query, results, top_k, diversity_weight)
- Heuristic reranker (NOT the neural one)
- Scores = base_score*0.5 + keyword_overlap*0.2 + position_bonus*0.01 + length_score*0.1 + confidence*0.1
- Applies MMR diversity if diversity_weight > 0

### Reranker._apply_diversity(results, diversity_weight)
- MMR algorithm: greedily selects items maximizing relevance-diversity tradeoff
- Uses Jaccard word set similarity to measure chunk similarity

### RAGRetrievalEngine.__init__(...)
- Initializes: QueryProcessor, NeuralReranker, ContextCompressor, HyDEGenerator
- Creates QdrantVectorStore instances for PDF and YouTube collections
- Sets cache dict (max_size=100)

### RAGRetrievalEngine.retrieve(query, video_id, document_id, workspace_id, ...)
- Main 8-step RAG pipeline:
  1. HyDE expansion
  2. Embed query
  3. Dense Qdrant search (PDF and/or YouTube)
  4. Load DB chunks for BM25
  5. BM25 sparse search
  6. RRF fusion
  7. Neural cross-encoder rerank
  8. Context compression + optimization
- Caches results by MD5 hash key
- Returns: {query, chunks, retrieval_time, metadata{latency}}

### get_rag_engine()
- Singleton: creates RAGRetrievalEngine once
- Returns cached _rag_engine_instance

---

## backend/app/ml/rag/hybrid_search.py

### BM25Indexer.fit(chunks)
- Tokenizes all chunk texts (lowercase word tokenization)
- Builds BM25Okapi model on the corpus

### BM25Indexer.search(query, top_k=20)
- Tokenizes query, gets BM25 scores for all documents
- Returns top_k chunks sorted by sparse_score

### reciprocal_rank_fusion(dense_results, sparse_results, k=60, top_n=20)
- For each result in each list: rrf_scores[key] += 1/(k + rank + 1)
- Merges by key (chunk_id or MD5 of text)
- Returns top_n sorted by combined rrf_score

---

## backend/app/ml/rag/hyde.py

### HyDEGenerator.generate_hypothetical_document(query)
- System prompt: "Write a technical paragraph answering the question"
- Calls generate_response(temperature=0.2, max_tokens=256)
- Returns hypothetical answer text
- Falls back to original query on failure

---

## backend/app/ml/rag/cross_reranker.py

### NeuralReranker.__init__(model_name)
- Loads CrossEncoder from local path or downloads from HuggingFace
- Device: CUDA if available, else CPU

### NeuralReranker.rerank(query, chunks, top_n=5)
- Creates pairs: [[query, chunk_text], ...]
- model.predict(pairs) -> relevance scores
- Sorts by score, returns top_n with rerank_score added

---

## backend/app/ml/speech/whisper_infer.py

### _configure_pytorch_threads()
- If no CUDA: sets PyTorch threads to min(cpu_count, 6)
- Sets OMP_NUM_THREADS and MKL_NUM_THREADS env vars
- Enables MKL-DNN for CPU performance

### _get_device()
- Calls _configure_pytorch_threads()
- Returns "cuda" if available and configured, else "cpu"

### transcribe(audio_path, db, video_id, video_metadata)
- Loads Whisper model (from local models/whisper/ or downloads)
- If long audio: chunks into WHISPER_CHUNK_LENGTH_SECONDS segments
- model.transcribe() for each chunk
- Merges segments, saves to youtube_transcripts table
- Returns: {segments, text, language, duration}

---

## backend/app/ml/youtube/yt_pipeline.py

### _extract_youtube_id(url)
- Regex patterns for: youtube.com/watch?v=, youtu.be/, youtube.com/embed/, youtube.com/shorts/
- Returns 11-char video ID or None

### process_video(url, output_dir, db, user_id, ...)
- get_video_info(url) -> metadata
- download_audio(url, output_dir) -> MP3 path
- check_audio_quality(raw_audio) -> quality dict
- extract_wav(raw_audio, wav_output, 16000Hz) -> WAV path
- Creates/updates YouTubeVideo DB record
- Creates YouTubeAudioFile records (raw + processed)
- Returns: {raw_audio, wav_audio, video_info, video_record}

---

## backend/app/ml/study/study_generator.py

### StudyGenerator.__init__()
- Loads Llama model: self.llm = get_llama_model()

### StudyGenerator._call_llm(prompt, max_tokens=2048)
- Calls self.llm(prompt, max_tokens, temperature=0.7)
- Returns raw text from choices[0].text

### StudyGenerator._extract_json(text)
- Tries direct JSON parse first
- Falls back to regex: looks for [...] or {...} pattern
- Returns parsed JSON or None

### StudyGenerator.generate_flashcards(chunks, count=10)
- Combines first 5 chunks (max 3000 chars)
- Prompts LLM for JSON array of {front, back} pairs
- Validates: both keys present, returns up to count valid cards

### StudyGenerator.generate_quiz(chunks, difficulty, count=5, history)
- Same text preparation
- Adaptive: if difficulty=adaptive, analyzes history correct/total ratio
- Prompts for JSON array of {question, options[4], correct_index, explanation}
- Validates: 4 options, correct_index in 0-3

### StudyGenerator.generate_concept_map(chunks)
- Prompts for JSON {nodes: [{id, label, description}], edges: [{source, target, label}]}
- Validates structure, returns {nodes, edges}

---

## backend/app/api/study.py

### _get_chunks_text(source_type, source_id, db)
- For "pdf": queries PDFChunk by document_id -> returns text list
- For "youtube": queries YouTubeTranscriptChunk by video_id -> returns text list

### _leitner_next_review(box_level)
- intervals = {1:1, 2:3, 3:7, 4:14, 5:30} days
- Returns: datetime.now(UTC) + timedelta(days=intervals[box_level])

### review_flashcard(card_id, req, db, current_user)
- Correct: times_correct++, box_level = min(box_level+1, 5)
- Wrong: box_level = 1
- Updates next_review via _leitner_next_review()

### answer_question(session_id, req, db, current_user)
- Checks is_correct = (req.answer_index == question.correct_index)
- Updates session.correct_answers if correct
- Calculates score = (correct_answers / answered_count) * 100
- Sets completed_at if all questions answered

---

## frontend/contexts/AppContext.tsx

### initializeAuth()
- Reads access_token cookie
- If present: calls authService.getCurrentUser()
- If user returned: setAuthenticated(true), setUser(userInfo)
- If failed: setAuthenticated(false)
- Uses useRef to prevent concurrent calls

### refreshHistory()
- Calls youtubeAPI.list() and pdfAPI.list() concurrently via Promise.allSettled
- Updates videoHistory and pdfHistory state

### startProcessing(type)
- Creates AbortController
- Sets isProcessing=true, processingType=type

### cancelProcessing()
- Calls abortController.abort()
- Resets processing state

---

## frontend/services/api.ts

### getCookie(name)
- Parses document.cookie string to find a cookie by name
- Returns value string or null

### api (Axios instance)
- Base URL from NEXT_PUBLIC_API_URL env var
- Request interceptor: reads 'access_token' cookie, adds Authorization header
- Response interceptor: on 401, deletes cookies and redirects to login

### youtubeAPI.process(url, force)
- POST /api/youtube/process
- timeout: 60 minutes (video processing can be slow)

### pdfAPI.upload(file, onProgress)
- Creates FormData, uploads multipart
- Uses onUploadProgress callback to report upload %



---


# 08 — Database Documentation

## Overview
DM-RSCE uses two databases:
1. **PostgreSQL** — Relational database for all structured data (users, documents, history, study aids)
2. **Qdrant** — Vector database for semantic similarity search (PDF chunks and YouTube transcript chunks)

---

## PostgreSQL Schema

### Table: `users`
Stores registered user accounts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, indexed | Auto-increment primary key |
| username | String(100) | UNIQUE, NOT NULL, indexed | Login username |
| email | String(255) | UNIQUE, NOT NULL, indexed | User email address |
| hashed_password | String(255) | NOT NULL | bcrypt-hashed password |
| is_active | Boolean | default=True | Account enabled/disabled |
| is_admin | Boolean | default=False | Admin privileges flag |
| created_at | DateTime | server_default=now() | Account creation timestamp |
| updated_at | DateTime | onupdate=now() | Last update timestamp |

**Relationships:**
- One user → Many `youtube_videos` (cascade delete)
- One user → Many `youtube_qa_history` (cascade delete)
- One user → Many `youtube_summary_history` (cascade delete)
- One user → Many `workspaces` (cascade delete)

---

### Table: `workspaces`
Groups of documents and videos for unified Q&A.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK | Auto-increment primary key |
| user_id | Integer | FK → users.id, indexed | Owner |
| name | String(100) | NOT NULL | Workspace name |
| description | Text | nullable | Optional description |
| created_at | DateTime | server_default=now() | Creation timestamp |
| updated_at | DateTime | onupdate=now() | Last update |

**Relationships:**
- Workspace → Many `youtube_videos`
- Workspace → Many `pdf_documents`
- Workspace → Many `chat_sessions`

---

### Table: `chat_sessions`
Groups chat messages into named sessions per workspace.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | String(100) | PK | UUID string |
| user_id | Integer | FK → users.id | Owner |
| workspace_id | Integer | FK → workspaces.id | Parent workspace |
| title | String(255) | NOT NULL | Session display title |
| created_at | DateTime | server_default=now() | Creation timestamp |

---

### Table: `chat_messages`
Individual messages inside a chat session.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK | Auto-increment |
| session_id | String(100) | FK → chat_sessions.id | Parent session |
| role | String(50) | NOT NULL | 'user' or 'assistant' |
| text | Text | NOT NULL | Message text content |
| citations | JSONB | nullable | Source references used |
| created_at | DateTime | server_default=now() | Timestamp |

---

### Table: `youtube_videos`
Metadata and processing state of each YouTube video per user.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Internal ID |
| user_id | Integer FK | Owner user |
| workspace_id | Integer FK | Optional workspace |
| video_id | String(50) | YouTube 11-char video ID |
| video_url | String(500) | Full YouTube URL |
| title | String(500) | Video title |
| description | Text | Video description (truncated to 1000 chars) |
| channel_name | String(500) | Channel name |
| channel_id | String(100) | YouTube channel ID |
| duration_seconds | Integer | Total duration |
| view_count / like_count | Integer | YouTube stats |
| published_at | DateTime | Upload date |
| audio_file_path | String(1000) | Path to downloaded MP3 |
| wav_file_path | String(1000) | Path to converted WAV |
| transcription_file_path | String(1000) | Path to transcript JSON |
| is_downloaded | Boolean | Audio download complete |
| is_transcribed | Boolean | Whisper transcription complete |
| is_indexed | Boolean | Embeddings stored in Qdrant |
| total_segments | Integer | # Whisper output segments |
| total_chunks | Integer | # indexable chunks |
| transcription_model | String(100) | Whisper model size used |
| chunk_strategy | String(50) | Chunking strategy name |

**Unique Constraint:** `(user_id, video_id)` — same video can't be added twice by same user.

---

### Table: `youtube_transcripts`
Stores each Whisper segment for a video.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| video_id | Integer FK | Parent video |
| segment_index | Integer | Position in transcript |
| segment_text | Text | Transcribed text of segment |
| start_time / end_time | Float | Timestamps in seconds |
| confidence_score | Float | Whisper confidence (avg log-prob) |
| no_speech_prob | Float | Probability of silence/no speech |

---

### Table: `youtube_transcript_chunks`
Larger, overlapping chunks created from multiple segments (for RAG).

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| video_id | Integer FK | Parent video |
| chunk_uid | String(64) | Unique hash ID for this chunk |
| chunk_index | Integer | Position in chunk sequence |
| strategy | String(50) | Chunking strategy used |
| text | Text | Full chunk text |
| start_time / end_time / duration | Float | Temporal span |
| num_segments | Integer | How many Whisper segments merged |
| avg_confidence | Float | Average confidence across segments |
| embedding | LargeBinary | Raw embedding bytes (stored locally) |
| embedding_model | String(200) | Model name |

---

### Table: `youtube_embeddings`
Tracks which transcript segments have been indexed in Qdrant.

| Column | Type | Description |
|--------|------|-------------|
| qdrant_point_id | String(100) | UNIQUE - Qdrant vector ID |
| qdrant_collection | String(100) | Collection name |
| embedding_model | String(200) | Model used for embedding |
| embedding_dimension | Integer | Default 384 |

---

### Table: `pdf_documents`
Uploaded and processed PDF files.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| workspace_id | Integer FK | Optional workspace |
| filename | String(255) | UNIQUE — filename as stored |
| file_path | String(500) | Absolute path to file |
| file_size | Integer | File size in bytes |
| total_pages | Integer | PDF page count |
| total_chunks | Integer | Number of text chunks created |
| status | String(50) | 'processing', 'completed', 'failed' |
| title / author | String | PDF metadata |

---

### Table: `pdf_chunks`
Text chunks extracted from PDFs.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| document_id | Integer FK | Parent PDF |
| chunk_id | String(100) | UNIQUE - UUID, matches Qdrant point ID |
| chunk_index | Integer | Position in document |
| text | Text | Chunk text content |
| embedding_dimension | Integer | Dimension of stored embedding |

---

### Table: `query_logs`
Q&A queries and their AI-generated answers (PDF module).

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| document_id | Integer FK | PDF document queried |
| question | Text | User's question |
| answer | Text | LLM-generated answer |
| confidence | Float | Retrieval confidence score |
| total_sources | Integer | Number of source chunks used |
| processing_time | Float | Seconds to generate |
| sources | JSONB | Array of source details |

---

### Table: `summary_logs`
Generated summaries for PDFs.

| Column | Type | Description |
|--------|------|-------------|
| document_id | Integer FK | Parent PDF |
| summary_text | Text | Full summary content |
| summary_length | String(20) | 'small', 'medium', 'large' |
| word_count | Integer | Word count of summary |
| key_points | JSONB | Array of extracted key points |

---

### Table: `evaluation_logs`
RAG quality metrics for each query.

| Column | Type | Description |
|--------|------|-------------|
| query_id | Integer FK | Linked query |
| faithfulness | Float | How well answer sticks to context |
| answer_relevance | Float | Relevance score |
| context_precision | Float | Precision of retrieved chunks |
| context_recall | Float | Recall of retrieved chunks |
| mrr | Float | Mean Reciprocal Rank |
| embedding_ms | Integer | Embedding latency (ms) |
| search_ms | Integer | Search latency (ms) |
| rerank_ms | Integer | Reranking latency (ms) |
| generation_ms | Integer | LLM generation latency (ms) |
| total_ms | Integer | Total end-to-end latency (ms) |

---

### Study Aids Tables

#### `study_flashcards`
| Column | Description |
|--------|-------------|
| user_id FK | Owner |
| source_type | 'pdf' or 'youtube' |
| source_id | document_id or video_id |
| front_text | Question side of card |
| back_text | Answer side of card |
| box_level | Leitner box (1-5) |
| next_review | Next scheduled review datetime |
| times_reviewed / times_correct | Statistics |

#### `quiz_sessions`
| Column | Description |
|--------|-------------|
| id | UUID string PK |
| user_id FK | Owner |
| difficulty | 'easy', 'medium', 'hard', 'adaptive' |
| total_questions | Count of questions |
| correct_answers | Count correct |
| score | Percentage score |
| completed_at | Completion timestamp (null if ongoing) |

#### `quiz_questions`
| Column | Description |
|--------|-------------|
| session_id FK | Parent session |
| question_text | MCQ question |
| options | JSONB array of 4 choices |
| correct_index | 0–3 correct answer index |
| user_answer | User's chosen index |
| is_correct | Boolean result |
| explanation | Why correct answer is right |

#### `concept_nodes`
Mind map nodes extracted from content.

| Column | Description |
|--------|-------------|
| node_id | String like 'n1', 'n2' |
| label | Concept name |
| description | Brief explanation |

#### `concept_edges`
Relationships between concept nodes.

| Column | Description |
|--------|-------------|
| source_node_id / target_node_id | Connected node IDs |
| label | Relationship verb ('uses', 'contains', etc.) |

---

## Qdrant Vector Database

### Collection: `pdf_documents`
- **Vector size:** 384 dimensions
- **Distance metric:** Cosine similarity
- **Payload fields stored per point:**
  - `text` — chunk text content
  - `document_filename` — filename for filtering
  - `document_id` — PostgreSQL document ID
  - `chunk_index` — position in document
  - `chunk_id` — UUID matching PostgreSQL chunk_id

### Collection: `youtube_transcripts`
- **Vector size:** 384 dimensions
- **Payload fields:**
  - `text` — chunk text
  - `youtube_video_id` — YouTube 11-char ID (for filtering)
  - `video_id` — PostgreSQL video ID
  - `start_time / end_time / duration` — temporal info
  - `chunk_index` — position
  - `chunk_uid` — unique chunk ID

### Why Two Separate Collections?
PDFs and YouTube videos have different metadata structures (page numbers vs. timestamps), making separate collections cleaner for filtering.

---

## Entity Relationship Summary

```
users (1) ─────── (N) workspaces
users (1) ─────── (N) youtube_videos
users (1) ─────── (N) study_flashcards
users (1) ─────── (N) quiz_sessions

workspaces (1) ── (N) youtube_videos
workspaces (1) ── (N) pdf_documents
workspaces (1) ── (N) chat_sessions

youtube_videos (1) ── (N) youtube_transcripts
youtube_videos (1) ── (N) youtube_transcript_chunks
youtube_videos (1) ── (N) youtube_qa_history
youtube_videos (1) ── (N) youtube_summary_history

pdf_documents (1) ── (N) pdf_chunks
pdf_documents (1) ── (N) query_logs
pdf_documents (1) ── (N) summary_logs

query_logs (1) ── (1) evaluation_logs
quiz_sessions (1) ── (N) quiz_questions
```

---

## Why PostgreSQL + Qdrant (Dual Database)?

| Requirement | Why PostgreSQL | Why Qdrant |
|-------------|----------------|------------|
| Store user data | Relational, ACID compliant | Not designed for relational |
| Text search | SQL queries | Not for keyword search |
| Semantic search | Cannot do vector math | Designed for it |
| History/logs | Structured, queryable | Overkill |
| Embeddings lookup | Would be slow (no ANN index) | Fast ANN with HNSW |



---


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



---


# 10 — Authentication & Security

## Overview
DM-RSCE uses **JWT (JSON Web Tokens)** for stateless authentication. The token is:
1. Generated on login by the backend
2. Stored in a **browser cookie** by the frontend
3. Sent on every API request via `Authorization: Bearer <token>` header
4. Verified by the backend on every protected route

---

## Files Involved

| File | Role |
|------|------|
| `backend/app/api/auth.py` | All auth endpoints + token logic |
| `backend/app/core/config.py` | JWT settings (secret, algorithm, expiry) |
| `frontend/services/auth.ts` | Frontend auth service |
| `frontend/services/api.ts` | Axios interceptor to attach token |
| `frontend/contexts/AppContext.tsx` | Global auth state management |

---

## Registration Flow (Signup)

```
User fills signup form
       ↓
POST /api/auth/signup
       ↓
Validate unique username & email (DB query)
       ↓
Hash password with bcrypt (passlib)
       ↓
bcrypt generates salt + hashes password
       ↓
Store User record in PostgreSQL
       ↓
Return: { message, username, email }
```

**Why bcrypt?**
- Bcrypt is one-way — passwords cannot be reversed
- It automatically includes a random salt
- Has adjustable cost factor (default 12 rounds)
- Maximum input is 72 bytes (bcrypt limitation — enforced in code)

---

## Login Flow

```
User enters username + password
       ↓
POST /api/auth/login
       ↓
Query User by username
       ↓
verify_password(plain, hashed) → bcrypt.checkpw()
       ↓
If valid: Create JWT payload
{
  "sub": username,
  "user_id": id,
  "iat": issued_at_timestamp,
  "exp": expiry_timestamp
}
       ↓
jwt.encode(payload, SECRET_KEY, algorithm="HS256")
       ↓
Return { access_token: "eyJ...", token_type: "bearer" }
       ↓
Frontend saves token to cookie: document.cookie = "access_token=eyJ..."
```

---

## Token Structure (JWT)

A JWT has 3 parts separated by dots: `header.payload.signature`

**Header:**
```json
{ "alg": "HS256", "typ": "JWT" }
```

**Payload (claims):**
```json
{
  "sub": "john",
  "user_id": 1,
  "iat": 1700000000,
  "exp": 1700086400
}
```

**Signature:**
`HMACSHA256(base64(header) + "." + base64(payload), SECRET_KEY)`

The signature is verified on every request to ensure the token wasn't tampered with.

---

## Request Authentication Flow

```
Frontend makes API call
       ↓
Axios interceptor reads cookie: getCookie('access_token')
       ↓
Adds header: Authorization: Bearer <token>
       ↓
Backend receives request
       ↓
get_current_user_dependency() checks:
  1. HTTPBearer (Swagger UI) credentials
  2. Authorization header (frontend calls)
       ↓
decode_token(token):
  - jwt.decode with verify_exp=True, leeway=60s
  - Extracts "sub" (username)
       ↓
Query User by username from DB
       ↓
Check user.is_active
       ↓
Return User object (used in route handler)
```

---

## Token Verification (decode_token function)

```python
payload = jwt.decode(
    token_clean,
    settings.jwt_secret_key,
    algorithms=["HS256"],
    options={"verify_exp": True, "verify_signature": True, "leeway": 60}
)
```

- **verify_exp=True:** Rejects expired tokens
- **verify_signature=True:** Rejects tampered tokens
- **leeway=60:** 60-second tolerance for clock skew between client/server

**Error Handling:**
- `ExpiredSignatureError` → 401 "Token expired"
- `InvalidTokenError` → 401 "Invalid token"
- Missing token → 401 "Authentication required"

---

## Logout Flow

The backend `/api/auth/logout` just returns a success message. The real logout happens on the **frontend** — it deletes the `access_token` cookie.

```javascript
// Frontend logout
document.cookie = "access_token=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;"
```

**Why stateless logout?**
No server-side session store needed. The token becomes invalid after its expiry time. This is a trade-off in JWT design — tokens cannot be truly "invalidated" before expiry without a token blacklist.

---

## Protected Routes Middleware

Every protected route uses `Depends(get_current_user_dependency)`:

```python
@router.post("/process")
async def process_video(
    payload: VideoRequest,
    current_user: User = Depends(get_current_user_dependency)
):
    ...
```

FastAPI automatically calls `get_current_user_dependency` before the route handler. If it raises `HTTPException(401)`, the request is rejected.

---

## Configuration

From `config.py`:
```python
jwt_secret_key = os.getenv("JWT_SECRET_KEY", "local-dev-secret-key-change-in-production")
jwt_algorithm = "HS256"
jwt_access_token_expire_minutes = 1440  # 24 hours
```

**IMPORTANT:** The secret key MUST be changed in production. The default value is insecure.

---

## Security Features

| Feature | Implementation |
|---------|---------------|
| Password hashing | bcrypt with automatic salting |
| Token signing | HMAC-SHA256 |
| Token expiry | 24 hours (configurable) |
| Clock skew tolerance | 60 seconds |
| Inactive account check | `user.is_active` verified on every request |
| CORS protection | Only whitelisted origins allowed |
| No cloud data leakage | All models run locally |

---

## Frontend State Management (Auth)

The `AppContext.tsx` maintains:
- `isAuthenticated: boolean`
- `user: User | null`

On app load (`useEffect`):
1. Check if `access_token` cookie exists
2. If yes → call `GET /api/auth/me` to verify token
3. If valid → set `isAuthenticated = true` and `user = {username, email, id}`
4. If invalid → clear auth state

**Auto-redirect on 401:**
The Axios response interceptor in `api.ts` automatically:
1. Deletes the `access_token` cookie
2. Redirects to `/auth/login` if a 401 is received



---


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



---


# 12 -- ML Models Documentation

## Model 1: Llama 3.1 8B Instruct (Local LLM)

### Overview
- Model: Meta-Llama-3.1-8B-Instruct
- Format: GGUF (Q4_K_M quantization)
- Size: ~4.5 GB on disk
- Path: models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf
- Library: llama-cpp-python 0.2.90

### Architecture
- 8 billion parameters
- Decoder-only Transformer
- 32 attention heads, 8 KV heads (Grouped Query Attention)
- RoPE (Rotary Position Embeddings) base=10000.0
- SwiGLU activation function
- 4096-token context window (native), extended possible

### Configuration
- n_ctx=1024 (context window in tokens)
- n_threads=8 (CPU threads for inference)
- n_gpu_layers=0 (CPU only, no GPU offloading)
- use_mmap=True (memory-mapped file - loads pages on demand)
- n_batch=64 (CPU-optimized batch size)
- rope_freq_base=10000.0 (standard RoPE frequency)
- verbose=False (suppress progress bars)

### Quantization (Q4_K_M)
- 4-bit quantization with K-means grouping
- 'M' = medium size (middle balance of quality vs speed)
- Weight precision reduced from float32 (4 bytes) to ~0.5 bytes per param
- Trade-off: ~5% quality loss vs 8x memory reduction
- Original: 16GB float16 -> Quantized: 4.5GB

### Usage
- Q&A generation (main answers)
- Summarization (video/PDF summaries)
- HyDE hypothetical document generation
- Flashcard generation (JSON output)
- Quiz question generation (JSON output)
- Concept map extraction (JSON output)
- Code review

### Chat Template (Llama 3.1 format)
Format:
<|begin_of_text|><|start_header_id|>system<|end_header_id|>
{SYSTEM_PROMPT}<|eot_id|>
<|start_header_id|>user<|end_header_id|>
{USER_MESSAGE}<|eot_id|>
<|start_header_id|>assistant<|end_header_id|>

Stop tokens: <|eot_id|>, <|end_of_text|>

### Thread Safety
threading.Lock() acquired before model() call, released after.
Prevents concurrent corruption of model state.

---

## Model 2: Whisper (ASR)

### Overview
- Source: OpenAI Whisper
- Sizes used: base (74M params) or tiny (39M params, fallback)
- Path: models/whisper/base.pt
- Library: openai-whisper

### Architecture
- Transformer encoder-decoder
- Encoder: Audio -> mel spectrogram -> encoder layers
- Decoder: Token-by-token text generation
- Trained on 680K hours multilingual audio
- 99 languages supported

### Configuration for YouTube transcription
- fp16=False (CPU, no GPU)
- verbose=False
- beam_size=3
- best_of=3
- temperature=0.0 (deterministic, greedy decoding)
- condition_on_previous_text=True
- language=None (auto-detect)
- word_timestamps=False (not needed for chunking)
- no_speech_threshold=0.6 (filter silence)
- logprob_threshold=-1.0

### Configuration for quick transcription (microphone input)
- beam_size=1, best_of=1 (faster)
- temperature=0.0
- condition_on_previous_text=False
- word_timestamps=False

### Long Audio Handling
- WHISPER_CHUNK_LENGTH_SECONDS=600 (10 minutes threshold)
- If audio > 600s: split into 600s chunks with 15s overlap
- Process each chunk separately (prevents OOM)
- Merge results: deduplicate overlapping segments by timestamp

### Output
- Segment: {text, start, end, avg_logprob, no_speech_prob}
- text: transcribed text for that segment
- avg_logprob: confidence (higher = more confident)
- no_speech_prob: probability it's silence (filter if > threshold)

---

## Model 3: paraphrase-multilingual-MiniLM-L12-v2 (Embeddings)

### Overview
- Source: HuggingFace sentence-transformers
- Path: models/embeddings/paraphrase-multilingual-MiniLM-L12-v2/
- Library: sentence-transformers 3.1.1
- Output: 384-dimensional dense vectors

### Architecture
- MiniLM: distilled from larger BERT-like models
- 12 Transformer encoder layers
- Multilingual: trained on 50+ languages
- Trained for paraphrase/semantic similarity detection
- Mean pooling over token embeddings -> sentence embedding

### Why 384 dimensions?
- Balance of expressiveness vs storage cost
- 384 floats = 1536 bytes per vector
- 1M vectors = ~1.4GB storage in Qdrant

### Performance
- Encoding speed: ~2000 sentences/sec on CPU
- Memory: ~120MB loaded model
- Quality: Excellent for semantic search in multilingual settings

---

## Model 4: ms-marco-MiniLM-L-6-v2 (Cross-Encoder Reranker)

### Overview
- Source: HuggingFace cross-encoder
- Path: models/reranker/ms-marco-MiniLM-L-6-v2/
- Library: sentence-transformers (CrossEncoder class)
- Output: Scalar relevance score (logit, no fixed range)

### Architecture
- BERT-style encoder (MiniLM)
- 6 Transformer layers
- Input: [query] [SEP] [passage] concatenated
- Output: single logit (positive = relevant)
- Trained on MS MARCO passage retrieval dataset (500K+ pairs)

### How it differs from bi-encoder
- Bi-encoder: encode independently -> cosine similarity (fast but less accurate)
- Cross-encoder: encode jointly -> see interactions (slower, more accurate)
- Cross-encoder cannot pre-compute document embeddings

### Usage in system
- Input: top 20 candidates from RRF
- Output: top 10 reranked by neural relevance
- Latency: ~100-500ms for 20 pairs on CPU

---

## Model 5: MeloTTS (Text-to-Speech)

### Overview
- Source: MyShell AI MeloTTS
- Model: VCTK multi-speaker English
- Library: melo>=0.1.0
- Output: WAV or MP3 audio

### Architecture (VITS)
- Variational Inference with adversarial learning for Text-to-Speech
- Text encoder (BERT-like)
- Stochastic duration predictor
- Flow-based decoder
- Discriminator for adversarial training
- End-to-end: text -> audio waveform directly

### Multi-speaker
- VCTK dataset: 110 English speakers (various accents)
- Speaker embedding selects which speaker voice to use
- API exposes: GET /api/speech/speakers for available speaker list

### Configuration
- language="EN" (default)
- speaker_idx: 0-based index of speaker
- speed: 0.5 to 2.0 (default 1.0)
- Max text: 1000 characters (enforced in code)

---

## Model Loading Strategy (Singleton Pattern)

All models use the singleton pattern to load once and reuse:

Python example (embedder.py):
- _embedder_instance = None (module-level global)
- get_embedder(): if None -> create Embedder() -> cache -> return cached

Thread safety for Llama:
- _model_lock = threading.Lock() (acquired before load and generate)
- _model_loading = False (prevents race condition during loading)
- _model_loaded = False (tracks completion)

Memory management:
- Models stay in RAM until server restart (or unload_model() called)
- gc.collect() called after embedding batches
- torch.set_num_threads() limits CPU parallelism

---

## Model Download Logic

If model not found locally:
- Embedder: auto-downloads from HuggingFace cache
- Whisper: auto-downloads to models/whisper/
- Llama: downloads from HuggingFace Hub if LLM_OFFLINE_MODE=false, else raises FileNotFoundError
- CrossEncoder: auto-downloads to models/reranker/
- MeloTTS: auto-downloads to models/tts/ (TTS_HOME env var)



---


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



---


# 14 -- RAG Pipeline Deep Dive

## What is RAG?
Retrieval-Augmented Generation. Instead of asking the LLM to answer from training data alone, we:
1. RETRIEVE relevant chunks from the user's actual documents
2. GENERATE an answer from those chunks using the LLM

Benefits:
- Accurate, document-specific answers
- Source citations (which chunk the info came from)
- No hallucination about the document content
- Works with any new document without retraining

---

## RAG Pipeline Steps (8 Steps in retrieve())

### Step 1: Query Preprocessing
QueryProcessor.preprocess_query(query):
- Lowercase, strip special chars
- Extract keywords (words > 2 chars, not stop words)
- Detect intent: explanation/how_to/reasoning/temporal/location/general
- Classify type: question/summary/list/search

QueryProcessor.expand_query(query):
- Returns original query + keyword-only version + question variant
- Multiple forms searched to improve recall

### Step 2: HyDE (Hypothetical Document Embeddings)
HyDEGenerator.generate_hypothetical_document(query):
- Asks LLM: "Write a technical paragraph answering: {query}"
- LLM generates a full hypothetical answer (temperature=0.2 for consistency)
- This hypothetical is embedded (not the original query)
- WHY: Short user query ("what is LSTM?") vs long document text creates embedding mismatch. The hypothesis is in the same "language" as the document.
- FALLBACK: If LLM fails, use original query

### Step 3: Dense Search (Semantic)
QdrantVectorStore.search():
- Embed the HyDE hypothetical document (or original query)
- Qdrant cosine similarity search
- Returns top 50 chunks with similarity scores
- Filter: by youtube_video_id or document_filename

### Step 4: Sparse Search (Lexical)
BM25Indexer.fit(all_chunks_from_db).search(query):
- Load all chunks from PostgreSQL for the specified document
- Build BM25Okapi index on chunk texts
- Search with tokenized query
- Returns top 50 chunks with sparse_score

Why both dense AND sparse?
- Dense: "what is a neural network?" matches "deep learning architectures" (semantic)
- Sparse: "LSTM" matches exactly "LSTM" even if embedding similarity is lower
- Combined: best of both worlds = higher recall

### Step 5: Reciprocal Rank Fusion (RRF)
reciprocal_rank_fusion(dense_results, sparse_results, k=60, top_n=20):
- For each document d, get its rank in dense list (rank_dense) and sparse list (rank_sparse)
- RRF_score(d) = 1/(60 + rank_dense + 1) + 1/(60 + rank_sparse + 1)
- Documents appearing in BOTH lists get additive scores
- k=60: prevents top-ranked items from dominating too much
- Returns merged list of top 20 candidates

Example:
- Chunk A: rank 1 in dense, rank 3 in sparse
  Score = 1/61 + 1/63 = 0.0164 + 0.0159 = 0.0323
- Chunk B: rank 1 in dense, not in sparse
  Score = 1/61 + 0 = 0.0164
- Chunk A wins because it appears in both!

### Step 6: Neural Cross-Encoder Reranking
NeuralReranker.rerank(query, candidates, top_n=10):
- Create pairs: [(query, chunk1_text), (query, chunk2_text), ...]
- CrossEncoder.predict(pairs) -> relevance scores
- Model: cross-encoder/ms-marco-MiniLM-L-6-v2
- Sort by rerank_score descending
- Return top 10

Why cross-encoder after RRF?
- Bi-encoder (used for initial search) is fast but less accurate
- Cross-encoder sees query+doc together -> understands interactions
- Too slow for all chunks -> applied only to top 20 candidates

### Step 7: Context Compression
ContextCompressor.compress(query, chunks):
- For each chunk: score sentences for relevance to query
- Remove sentences below threshold
- Remove near-duplicate sentences (high Jaccard similarity)
- Combine remaining sentences back into compressed chunk text
- WHY: Removes noise, lets LLM see more relevant information within token budget

### Step 8: Context Optimization
Reranker._optimize_context_size(chunks, max_tokens):
- Estimate tokens: len(text) / 4 chars per token
- Sum tokens of all chunks
- If total > budget: trim last chunks to fit
- Ensures LLM context window is not exceeded

---

## Caching Strategy
RAGRetrievalEngine uses in-memory cache:
- Key: MD5 hash of (query, video_id, document_id, workspace_id, top_k)
- Value: full retrieve() result dict
- Max size: 100 entries (FIFO eviction)
- Cache hit: return immediately, skip all 8 steps
- WHY: Same question asked again (common in conversation) returns instantly

---

## Prompt Construction (format_qa_prompt)
System message: PDF_QA_SYSTEM_PROMPT or YOUTUBE_QA_SYSTEM_PROMPT
- Instructs LLM to use context
- Instructs to cite with [Excerpt N] format
- Instructs to use general knowledge if context is empty
- Handles English and Urdu responses

Context formatting:
- "Context:"
- "[Excerpt 1]: {chunk1_text} (source: page X)"
- "[Excerpt 2]: {chunk2_text} (start: 02:34)"
- etc.

Chat history (if provided):
- Prior user/assistant turns included before current question
- Enables follow-up questions

---

## Evaluation Metrics (evaluator.py)
After each Q&A, metrics are calculated and saved to evaluation_logs:
- Faithfulness: Is the answer supported by the retrieved context?
- Answer Relevance: Is the answer relevant to the question?
- Context Precision: Of retrieved chunks, what fraction are actually relevant?
- Context Recall: What fraction of needed information was retrieved?
- MRR (Mean Reciprocal Rank): Average of 1/rank of first correct result
- Latency breakdown: embedding_ms, search_ms, rerank_ms, generation_ms, total_ms

---

## RAG for YouTube vs PDF
Same pipeline, different Qdrant collection:
- PDF: searches 'pdf_documents' collection, filters by document_filename
  -> Sources include page numbers: "page 12 of document"
- YouTube: searches 'youtube_transcripts' collection, filters by youtube_video_id
  -> Sources include timestamps: "at 02:34 in video"

---

## Why Not Fine-Tuning Instead of RAG?
Fine-tuning problems:
1. Expensive: requires GPU, hours/days of training
2. Static: model must be retrained for each new document
3. Hallucination risk: model may blend multiple documents
4. No citations: cannot point to exact source location

RAG advantages:
1. No training cost: works with any document immediately
2. Dynamic: new documents added instantly
3. Accurate: answer grounded in specific retrieved text
4. Citations: exact source chunks returned to user
5. Privacy-preserving: documents stay local, not embedded in model weights



---


# 15 -- Frontend Documentation

## Framework
Next.js 15 with App Router and TypeScript. Uses Tailwind CSS for styling, Framer Motion for animations.

---

## Pages and Routing

### Landing Page (/)
File: app/page.tsx
- Hero section: "Your Second Super Brain" headline with gradient text
- Feature cards: PDF Intelligence, YouTube Analysis, Local Privacy
- Handles authentication state: if logged in, Get Started -> /dashboard; else -> /auth/login
- Animations: Framer Motion fade-in-up, hover effects on feature cards
- Background blobs: decorative gradient blobs (rose, teal)

### Login Page (/auth/login)
File: app/auth/login/page.tsx
- Form: username, password fields
- Calls authAPI.login() -> saves token to cookie
- On success: router.push('/dashboard')
- Error: displays error message

### Signup Page (/auth/signup)
File: app/auth/signup/page.tsx
- Form: username, email, password fields
- Calls authAPI.signup() -> then auto-logs in
- On success: router.push('/dashboard')

### Dashboard (/dashboard)
File: app/dashboard/page.tsx
- Main application view after login
- Uses DashboardLayout (sidebar + content area)
- Active tab determines what content area shows:
  - 'pdf': PDF upload + list + chat
  - 'youtube': YouTube URL input + list + chat
  - 'chat': Raw chat interface
  - 'summary': Summary view
  - 'code': Code review with Monaco editor

---

## Global State (AppContext)

File: contexts/AppContext.tsx

State managed:
- user: {username, email, id, is_active, is_admin}
- isAuthenticated: boolean
- messages: ChatMessage[] (current conversation)
- currentChatContext: {pdfId?, videoId?, codeId?}
- sidebarOpen: boolean
- activeTab: 'pdf'|'youtube'|'chat'|'summary'|'code'
- pdfHistory: array of PDF document objects
- videoHistory: array of YouTube video objects
- isProcessing: boolean (video/PDF being processed)
- processingType: 'video'|'pdf'|null
- abortController: AbortController|null (for cancellation)

Key behaviors:
- On mount: reads cookie, calls /api/auth/me to restore session
- On currentChatContext change: clears messages (each document has separate chat)
- On isAuthenticated change: loads/clears pdfHistory and videoHistory
- Chat context saved to localStorage (survives page refresh)

---

## API Service (services/api.ts)

### Axios Instance Setup
- Base URL: NEXT_PUBLIC_API_URL env var (empty string in dev, proxied via next.config.js)
- Request interceptor: reads access_token cookie -> adds Authorization: Bearer header
- Response interceptor: on 401 -> delete cookie -> redirect to /auth/login

### API Namespaces

authAPI:
- login(username, password) -> POST /api/auth/login
- signup(username, email, password) -> POST /api/auth/signup
- logout() -> POST /api/auth/logout
- getCurrentUser() -> GET /api/auth/me

pdfAPI:
- upload(file, onProgress) -> POST /api/pdf/upload (multipart)
- ask(question, filename, documentId, topK, chatHistory) -> POST /api/pdf/ask
- summarize(filenameOrId, summaryType, documentId, force) -> POST /api/summarize/generate
- list() -> GET /api/pdf/list
- get(pdfId) -> GET /api/pdf/{pdfId}
- delete(pdfId) -> DELETE /api/pdf/{pdfId}
- getQAHistory(documentId, limit, offset) -> GET /api/pdf/qa/history

youtubeAPI:
- process(url, force) -> POST /api/youtube/process (60min timeout)
- qa(query, videoId, includeSources, saveHistory, chatHistory) -> POST /api/youtube/qa
- summarize(videoId, summaryType, options) -> POST /api/youtube/summarize (60min timeout)
- getVideo(videoId) -> GET /api/youtube/video/youtube/{videoId}
- list() -> GET /api/youtube/videos
- getSummary(videoId, summaryType) -> GET /api/youtube/summary
- getQAHistory(userId, videoId, limit, offset) -> GET /api/youtube/qa/history
- getTranscript(videoId) -> GET /api/youtube/transcript/{videoId}

speechAPI:
- transcribe(audioFile) -> POST /api/speech/transcribe (multipart)
- synthesize(text, voice, language, speakerIdx) -> POST /api/speech/synthesize (returns audio blob)
- getSpeakers() -> GET /api/speech/speakers

studyAPI:
- generateFlashcards(sourceType, sourceId, count) -> POST /api/study/flashcards/generate
- getFlashcards(sourceType, sourceId, dueOnly) -> GET /api/study/flashcards
- reviewFlashcard(cardId, correct) -> POST /api/study/flashcards/{cardId}/review
- startQuiz(sourceType, sourceId, difficulty, questionCount) -> POST /api/study/quiz/start
- answerQuestion(sessionId, questionId, answerIndex) -> POST /api/study/quiz/{sessionId}/answer
- getQuizResults(sessionId) -> GET /api/study/quiz/{sessionId}/results
- getStudyAnalytics() -> GET /api/study/analytics

codeAPI:
- getProjects() -> GET /api/code/projects
- review(code, language, messages) -> POST /api/code/review

---

## Key Components

### DashboardLayout
File: components/layout/DashboardLayout.tsx
- Fixed sidebar on left (collapsible)
- Main content area on right
- Responsive: sidebar collapses on mobile

### Sidebar
File: components/layout/Sidebar.tsx
- Navigation tabs: PDF, YouTube, Chat, Summary, Code
- Shows list of uploaded PDFs and YouTube videos
- Clicking a document: sets currentChatContext, switches to chat tab

### ChatInterface
File: components/chat/ChatInterface.tsx
- Message list with user (right-aligned) and assistant (left-aligned) bubbles
- Source citations displayed below assistant messages
- Text input + send button
- Voice recorder button (mic icon)
- Voice player button (speaker icon) for last assistant message
- Loads chat history from API on context change

### VoiceRecorder
File: components/voice/VoiceRecorder.tsx
- Uses MediaRecorder API (browser built-in)
- Records audio in WebM format
- On stop: sends to POST /api/speech/transcribe
- On success: fills chat input with transcribed text

### VoicePlayer
File: components/voice/VoicePlayer.tsx
- Calls POST /api/speech/synthesize with answer text
- Response is audio blob (WAV/MP3)
- Creates URL.createObjectURL(blob) -> HTML5 Audio element
- Plays audio in browser

### PDFUpload
File: components/pdf/PDFUpload.tsx
- Uses react-dropzone for drag-and-drop
- Shows upload progress via onUploadProgress callback
- On success: refreshHistory(), setChatContext({pdfId: id})

### YouTubeProcessor
File: components/youtube/YouTubeProcessor.tsx
- URL text input with paste support
- Process button with loading state
- Shows processing stages: downloading, transcribing, embedding
- Supports cancellation via AbortController
- On success: refreshHistory(), setChatContext({videoId: ytId})

---

## Dependencies and Their Roles

| Dependency | Purpose |
|-----------|---------|
| next 15.0 | App Router, SSR, routing |
| react 19.0 | UI component library |
| typescript 5.3 | Type safety |
| tailwindcss 3.3.6 | CSS utility classes |
| axios 1.6.2 | HTTP client with interceptors |
| framer-motion 10.16 | Animations and transitions |
| zustand 4.4.7 | Some local state management |
| recharts 3.8.1 | Admin analytics charts |
| lucide-react | SVG icon library (Brain, FileText, Video etc.) |
| @monaco-editor/react 4.7.0 | VS Code editor for code review |
| @xyflow/react 12.11 | Concept map node-edge graph |
| react-dropzone 14.2.3 | PDF drag-and-drop upload |
| react-hot-toast 2.4.1 | Toast notification popups |
| canvas-confetti 1.9.4 | Confetti animation on high quiz scores |
| date-fns 2.30 | Date formatting for timestamps |

---

## Performance Considerations

### Memory Limit
package.json dev/build scripts use:
  node --max-old-space-size=4096
Allows Node.js to use up to 4GB RAM (prevents OOM during Next.js build with AI-heavy UI)

### API Timeouts
- YouTube process: 60 minute timeout (video downloads + transcription are slow)
- YouTube summarize: 60 minute timeout

### Auth State Initialization
- Uses useRef (authInitializedRef) to prevent multiple simultaneous auth checks
- Prevents race condition when multiple effects trigger initializeAuth

### Message Clearing
- useEffect watching currentChatContext -> setMessages([])
- Each document has its own isolated chat history
- No cross-contamination between PDF and YouTube chats



---


# 16 — Viva Questions Part 1

## SECTION 1: Basic Questions

**Q1. What does DM-RSCE stand for?**
A: Dynamic Multi-Modal Research Synthesis and Content Enrichment. An AI-powered research assistant that processes PDFs and YouTube videos with Q&A, summarization, and study aids — all offline.

**Q2. What problem does your project solve?**
A: Students spend hours reading PDFs or watching videos. DM-RSCE lets users ask questions in natural language and get accurate answers with citations, summaries, and AI study materials — without sending data to any cloud.

**Q3. What is RAG?**
A: Retrieval-Augmented Generation. Instead of relying on LLM training data alone, RAG RETRIEVES relevant document chunks first, then generates an answer grounded in that specific context — ensuring accuracy and citations.

**Q4. What is a Vector Database? Why Qdrant?**
A: A vector database stores text embeddings (numerical vectors) and finds similar vectors efficiently using ANN algorithms. Qdrant chosen for: open-source, local deployment, payload filtering (by document_id/video_id), and HNSW-based fast search.

**Q5. What are embeddings?**
A: Numerical representations of text (e.g., 384 floats). Semantically similar sentences have vectors close in space. Model: paraphrase-multilingual-MiniLM-L12-v2 (384 dimensions, multilingual, 120MB).

**Q6. What LLM is used and why local?**
A: Meta Llama 3.1 8B Instruct in GGUF Q4_K_M format (~4.5GB). Run locally for: privacy (data never leaves machine), no API costs, offline capability, CPU inference via llama-cpp-python.

**Q7. What is GGUF format?**
A: GPT-Generated Unified Format for quantized LLM models. Quantization reduces precision (float32 to 4-bit) to shrink size and speed up CPU inference. Q4_K_M = 4-bit K-means quantization — good balance of speed and quality.

**Q8. What is Whisper?**
A: OpenAI speech recognition model trained on 680K hours of multilingual audio. Uses Transformer encoder-decoder architecture. Audio → mel spectrograms → encoder → decoder → text tokens. Auto-detects language, handles accents.

**Q9. What is MeloTTS?**
A: Text-to-speech model by MyShell AI. Uses VITS (Variational Inference with adversarial learning for end-to-end TTS) architecture. Multi-speaker English VCTK model produces natural-sounding audio.

**Q10. What is BM25?**
A: Best Match 25 — lexical ranking algorithm based on term frequency and inverse document frequency. Catches exact keyword matches that semantic search misses. Combined with vector search = hybrid search for better recall.
## SECTION 2: Intermediate Technical Questions

**Q11. What is Reciprocal Rank Fusion (RRF)?**
A: Merges multiple ranked lists. Formula: RRF(d) = sum(1/(k+rank_of_d)) where k=60. Documents appearing high in both dense AND sparse rankings get highest combined scores. Used to merge BM25 + Qdrant results.

**Q12. What is HyDE?**
A: Hypothetical Document Embeddings. LLM generates a hypothetical answer to the query, that answer is embedded (not the query itself). The hypothesis is longer and domain-specific, matching relevant chunks better.

**Q13. Cross-Encoder vs Bi-Encoder?**
A: Bi-encoder encodes query and doc separately — fast (pre-computed), less accurate. Cross-encoder takes query+doc concatenated as input — slower but much more accurate. We use cross-encoder/ms-marco-MiniLM-L-6-v2 to rerank top 20 results.

**Q14. How does Leitner Spaced Repetition work?**
A: 5 boxes with intervals: Box1=1day, Box2=3days, Box3=7days, Box4=14days, Box5=30days. Correct answer: box_level++ (max 5), review pushed out. Wrong answer: box_level=1, review tomorrow.

**Q15. How does adaptive quiz difficulty work?**
A: If past score >= 80%: generate hard questions. >= 50%: medium. < 50%: easy questions with hints. LLM prompt is adjusted accordingly.

**Q16. How are PDFs chunked?**
A: Sliding window: chunk_size=500 tokens, overlap=50 tokens. PyMuPDF extracts text per page, NLTK splits on sentence boundaries.

**Q17. How are YouTube transcripts chunked?**
A: Time-based, not token-based. Adjacent Whisper segments merged into 30-120 second windows with overlap. Preserves start_time/end_time for timestamp citations.

**Q18. How does thread safety work for LLM?**
A: threading.Lock() (_model_lock) acquired before model() call and released after. Prevents concurrent requests from corrupting model state.

**Q19. How does transcription avoid blocking the async event loop?**
A: asyncio.get_event_loop().run_in_executor(ThreadPoolExecutor) runs Whisper in a separate thread. The event loop continues handling other requests. 3600s timeout prevents hung transcriptions.

**Q20. Why Singleton pattern for ML models?**
A: Loading takes 10-60 seconds, uses GBs of RAM. Singleton loads once and reuses. Without it, every API call would reload from disk — unusably slow.

## SECTION 3: Advanced Questions

**Q21. Explain the composite unique constraint on youtube_videos.**
A: UNIQUE(user_id, video_id) — same YouTube video can be added by multiple users (so video_id alone cannot be unique), but one user cannot add the same video twice.

**Q22. What is JSONB in PostgreSQL?**
A: Binary JSON type. Faster than JSON (binary storage), supports indexing on JSON keys, allows operators like -> (get key) and @> (containment). Used for sources, key_points, options arrays.

**Q23. What is cascade='all, delete-orphan' in SQLAlchemy?**
A: When parent is deleted, all child records delete automatically. delete-orphan cleans up children without parents. Example: deleting User deletes all their videos, workspaces, history.

**Q24. What is HNSW used by Qdrant?**
A: Hierarchical Navigable Small World — graph-based ANN algorithm. Multi-layer graph where upper layers have long-range connections, lower layers have local ones. O(log N) search with >95% recall.

**Q25. What design patterns are used?**
A: Singleton (ML models), Repository (crud_pdf.py), Dependency Injection (FastAPI Depends), Strategy (different chunking for PDF vs YouTube), Factory (get_embedder() etc.), Pipeline (YouTube processing), Context Object (AppContext React).

**Q26. What is MMR (Maximal Marginal Relevance)?**
A: mmr_score = relevance - (diversity_weight * (1-diversity)). Balances relevance and diversity. Prevents returning 5 near-identical chunks. Selects items that are relevant AND different from already-selected items.

**Q27. How does bcrypt work?**
A: One-way hash: generates random salt, combines with password, hashes using Blowfish cipher (multiple rounds). Stored as single string (salt + hash). Cannot be reversed. Each password has unique salt (rainbow table attacks fail).

**Q28. What is the JWT payload in this system?**
A: {sub: username, user_id: id, iat: issued_at_timestamp, exp: expiry_timestamp}. Signed with HMAC-SHA256. Verified on every request.

**Q29. How does CORS work here?**
A: Backend allows only whitelisted origins (localhost:3000, production domain). Browser sends preflight OPTIONS request. Backend adds Access-Control-Allow-Origin headers. Prevents unauthorized cross-origin requests.

**Q30. What happens when LLM model file is missing?**
A: If LLM_OFFLINE_MODE=true, raises FileNotFoundError with clear message. If false, attempts HuggingFace Hub download. System fails gracefully with meaningful error.

## SECTION 4: Library Questions

**Q31. What does yt-dlp do?**  A: Downloads YouTube audio (best quality MP3/M4A). Handles age restrictions, various URL formats, extracts metadata.
**Q32. What does PyMuPDF (fitz) do?**  A: Opens PDFs, extracts text/images/metadata per page.
**Q33. What is librosa?**  A: Audio analysis library — loads audio at specified sample rates.
**Q34. What is pydantic?**  A: Data validation library. FastAPI uses it to validate request/response JSON schemas automatically.
**Q35. What is uvicorn?**  A: ASGI server that runs FastAPI (like Gunicorn for WSGI apps).
**Q36. What is static_ffmpeg?**  A: Python package that bundles FFmpeg binary and adds it to PATH automatically.
**Q37. What is loguru?**  A: Python logging with better formatting and simpler API than standard logging.
**Q38. What is peft?**  A: Parameter-Efficient Fine-Tuning — for LoRA adapter support (commented out, planned for future).
**Q39. What is @monaco-editor/react?**  A: Monaco code editor (VS Code editor) embedded in React — used for code review feature.
**Q40. What is canvas-confetti?**  A: Confetti animation effects shown when quiz score is high.

## SECTION 5: Performance & Security

**Q41. Biggest performance bottleneck?**  A: LLM inference on CPU — 2-8 minutes for 400 tokens. GPU (n_gpu_layers > 0) would reduce to seconds.
**Q42. How is memory efficiency maintained for embeddings?**  A: Process in batches of 32, gc.collect() after each batch, torch.set_num_threads(1) during loading, safetensors format, memory-mapped loading.
**Q43. RAG cache strategy?**  A: In-memory dict, max 100 entries. Key = MD5 hash of (query, video_id, doc_id, workspace_id, top_k). FIFO eviction when full.
**Q44. SQL injection protection?**  A: SQLAlchemy ORM uses parameterized queries — user input never interpolated into SQL strings directly.
**Q45. Why not store JWT in localStorage?**  A: localStorage vulnerable to XSS. Cookies with HttpOnly flag (should be set in production) cannot be read by JavaScript.

## SECTION 6: Code Review Feature

**Q46. What is the code review feature?**
A: Users paste code, select language (Python, JavaScript, etc.), and the LLM reviews it. Uses Monaco Editor (VS Code editor in browser). Backend endpoint: POST /api/code/review. LLM provides feedback on bugs, improvements, and best practices.

## SECTION 7: Workspace Feature

**Q47. What is a Workspace?**
A: Groups multiple PDFs and YouTube videos together. Q&A searches across ALL documents in the workspace simultaneously. Useful for research projects combining multiple sources.

**Q48. How does workspace Q&A work differently?**
A: RAG engine receives workspace_id. Queries all PDFs and videos in that workspace at once. Qdrant search uses OR filters across multiple document filenames and video IDs.

## SECTION 8: Model Architecture

**Q49. Describe the embedding model architecture.**
A: paraphrase-multilingual-MiniLM-L12-v2 — 12-layer MiniLM Transformer, 384 output dimensions. Trained on paraphrase mining in 50+ languages. Input: any text, output: 384-dim normalized vector.

**Q50. Describe Llama 3.1 8B architecture.**
A: 8 billion parameter decoder-only Transformer. Rotary Position Embeddings (RoPE), Grouped Query Attention (GQA), SwiGLU activations. Fine-tuned for instruction following. Q4_K_M quantization reduces to ~4.5GB from original 16GB.



---


# 17 -- Speech Module (ASR + TTS)

## Overview
The Speech module provides two capabilities:
1. ASR (Automatic Speech Recognition): Whisper converts microphone audio to text
2. TTS (Text-to-Speech): MeloTTS converts AI answer text to audio

---

## ASR: Whisper

### Use Cases
A: YouTube audio transcription (large scale, called from yt_qa.py via thread pool)
B: User microphone transcription (quick, called from speech.py browser recording)

### File: backend/app/ml/speech/whisper_infer.py
Main function: transcribe(audio_path, db, video_id, video_metadata)

### YouTube Transcription Flow
1. _configure_pytorch_threads(): set num_threads = min(cpu_count, 6), enable MKL-DNN
2. _get_device(): "cuda" if GPU else "cpu"
3. Load model: check models/whisper/base.pt, else models/whisper/tiny.pt, else download
4. Check audio duration via soundfile.info()
5. If duration > WHISPER_CHUNK_LENGTH_SECONDS (600s = 10 min):
   - Split audio into 600s chunks with 15s overlap (via ffmpeg)
   - Process each chunk independently
   - Merge: deduplicate overlapping segments by timestamp
6. model.transcribe() with configured params:
   - fp16=False (CPU)
   - beam_size=3 (beam search for better accuracy)
   - temperature=0.0 (deterministic)
   - condition_on_previous_text=True (coherent long transcription)
   - no_speech_threshold=0.6 (filter silence segments)
7. For each segment: save YouTubeTranscript record to DB
8. Update YouTubeVideo: is_transcribed=True, total_segments=N

### Browser Microphone Transcription Flow (speech.py)
1. User records audio in browser (MediaRecorder -> WebM file)
2. POST /api/speech/transcribe with audio file
3. save to temp dir, FFmpeg convert to WAV 16kHz
4. Load Whisper base (or tiny if base not found)
5. model.transcribe() with fast settings: beam_size=1, best_of=1, temperature=0.0
6. Return: {status, text, language, model_used}

### Thread Pool Isolation
YouTube transcription runs in ThreadPoolExecutor with 1 worker:
- _get_transcription_executor(): singleton ThreadPoolExecutor(max_workers=1)
- _transcribe_with_timeout(): submits _run_transcription to executor, awaits with timeout
- Uses asyncio.get_event_loop().run_in_executor() to avoid blocking FastAPI event loop
- Creates separate DB session in the thread (SQLAlchemy sessions are not thread-safe)
- Timeout: WHISPER_TRANSCRIPTION_TIMEOUT (default 3600s = 1 hour)

---

## TTS: MeloTTS

### File: backend/app/ml/speech/tts_melo.py
Class: MeloTTSEngine + get_melo_tts() singleton

### Architecture (VITS)
VITS = Variational Inference with adversarial learning for Text-to-Speech
- Text Encoder: converts input text to hidden representations
- Stochastic Duration Predictor: determines how long each phoneme is spoken
- Posterior Encoder: encodes audio into latent space
- Flow-based Decoder: converts latent to waveform
- Multi-Period Discriminator: adversarial training for natural-sounding output
- End-to-end: text -> waveform directly (no mel spectrogram intermediate)

### Multi-Speaker
Model: VCTK dataset (110 English speakers, various British/American accents)
Each speaker has a speaker embedding that shapes the voice characteristics.
Speaker IDs 0-109 (or however many are in the VCTK model)

### Endpoints

GET /api/speech/speakers
- Loads MeloTTS model (singleton)
- Returns list of available speakers with ids and names

POST /api/speech/synthesize
Body: {text, language, speaker_idx, speed}
1. Validate text (not empty, max 1000 chars)
2. get_melo_tts() -> load singleton MeloTTSEngine
3. tts.synthesize(text, output_path, speaker_id, speed, language)
4. Check file header: MP3 (FF F3/FF FB/ID3) or WAV (RIFF)
5. Return FileResponse (audio file binary)

Frontend:
- Calls speechAPI.synthesize() with {responseType: 'blob'}
- Creates URL.createObjectURL(audioBlob)
- HTML5 Audio element plays the blob URL

---

## Audio Format Pipeline

Browser Audio Capture:
MediaRecorder records in WebM (Opus codec) -> POST to backend

Backend converts:
WebM -> FFmpeg -> WAV 16kHz mono -> Whisper

YouTube audio:
yt-dlp downloads MP3/M4A -> FFmpeg extracts WAV 16kHz -> Whisper

TTS Output:
MeloTTS synthesizes -> saves WAV -> check header -> return as FileResponse

---

## CPU Optimization Settings

For Whisper on CPU:
- torch.set_num_threads(min(cpu_count, 6))
- torch.set_num_interop_threads(min(cpu_count, 6))
- OMP_NUM_THREADS env var set
- MKL_NUM_THREADS env var set
- mkldnn.enabled = True (Intel MKL-DNN acceleration)

For TTS:
- torch.set_num_threads(min(cpu_count, 6)) in speech.py setup
- USE_CPU_OPTIMIZED_MODEL env var controls model selection

---

## Error Handling

Whisper fast path (speech.py):
- Try fast transcription with base/tiny model
- If fails: fallback to whisper_infer.transcribe() (full pipeline)
- Both return same response format

MeloTTS:
- If synthesis fails: HTTP 500 with error detail
- Model loading failure: HTTP 500

Thread pool:
- FutureTimeoutError (concurrent.futures): raised if transcription exceeds timeout
- CancelledError: if server shutting down during transcription

---

## Why Whisper for ASR?
- Open-source (MIT license)
- High accuracy across languages (including Urdu)
- Handles accents, background noise, technical terms
- Runs locally on CPU (base model ~74M params)
- Auto language detection
- Alternative: Google Cloud Speech API (requires internet, has costs)

## Why MeloTTS for TTS?
- Open-source (MIT license), runs locally
- Multi-speaker (110 different voices)
- High quality VITS architecture
- No API costs vs ElevenLabs/OpenAI TTS
- Configurable speed
- Alternative: gTTS (requires Google internet), espeak (robotic quality)



---


# 18 — Quick Revision Notes (Read 1 Hour Before Viva)

## Project Name
DM-RSCE = Dynamic Multi-Modal Research Synthesis and Content Enrichment

## What It Does
- Upload PDFs and YouTube URLs
- Ask questions in natural language → AI answers with citations
- Generate summaries, flashcards, quizzes, concept maps
- Voice input (Whisper ASR) + voice output (MeloTTS)
- All offline — no external cloud APIs

## Tech Stack
| Frontend | Next.js 15, TypeScript, Tailwind CSS, Framer Motion, Zustand |
| Backend | FastAPI, Python, SQLAlchemy, PostgreSQL, Qdrant |
| AI/ML | Llama 3.1 8B (GGUF), Whisper, SentenceTransformers, MeloTTS |

## Core Pipeline (RAG)
1. User asks question
2. HyDE: LLM generates hypothetical answer → embed
3. Dense search: Qdrant cosine similarity (top 50)
4. Sparse search: BM25 on DB chunks (top 50)
5. RRF: Merge dense + sparse results
6. Cross-Encoder rerank: ms-marco-MiniLM (top 10)
7. Context compress
8. Format Llama prompt (system + context + question)
9. LLM generates answer
10. Return answer + source citations

## YouTube Pipeline
URL → extract ID → yt-dlp download → FFmpeg WAV → Whisper transcribe → chunk → embed → Qdrant

## PDF Pipeline
Upload → PyMuPDF extract text → chunk (500 tokens, 50 overlap) → embed → Qdrant

## Auth Flow
Signup → bcrypt hash → DB store | Login → bcrypt verify → JWT sign → cookie | Request → cookie read → JWT decode → DB lookup → user

## JWT
- HS256 algorithm
- Payload: {sub: username, user_id, iat, exp}
- 24-hour expiry (1440 minutes)
- Stored in browser cookie, sent as Authorization Bearer header

## Database Tables (PostgreSQL)
- users, workspaces, chat_sessions, chat_messages
- youtube_videos, youtube_transcripts, youtube_transcript_chunks, youtube_embeddings, youtube_audio_files
- youtube_qa_history, youtube_summary_history
- pdf_documents, pdf_chunks, query_logs, summary_logs, evaluation_logs
- study_flashcards, quiz_sessions, quiz_questions, concept_nodes, concept_edges

## Qdrant Collections
- pdf_documents (384-dim, cosine) — filtered by document_filename
- youtube_transcripts (384-dim, cosine) — filtered by youtube_video_id

## Algorithms
- BM25Okapi: Lexical search (TF-IDF based)
- Cosine Similarity: Vector search
- RRF: Rank fusion formula = 1/(k + rank), k=60
- MMR: Maximal Marginal Relevance for diversity
- HNSW: Hierarchical graph for ANN search (Qdrant internal)
- Leitner: Spaced repetition boxes 1-5 (1/3/7/14/30 days)
- Adaptive quiz: score-based difficulty adjustment

## Design Patterns
- Singleton: get_embedder(), get_llama_model(), get_rag_engine(), get_melo_tts()
- Dependency Injection: FastAPI Depends()
- Repository: crud_pdf.py
- Pipeline: YouTube processing stages
- Context Object: AppContext.tsx in React

## Key File Locations
- Backend entry: backend/main.py
- Config: backend/app/core/config.py
- DB models: backend/app/db/models.py
- Auth: backend/app/api/auth.py
- RAG engine: backend/app/ml/rag/retrieval_engine.py
- LLM runner: backend/app/ml/llm/llama_runner.py
- Embedder: backend/app/ml/embeddings/embedder.py
- Whisper: backend/app/ml/speech/whisper_infer.py
- Study generator: backend/app/ml/study/study_generator.py
- Frontend context: frontend/contexts/AppContext.tsx
- API service: frontend/services/api.ts

## Important Numbers
- Embedding dimension: 384
- Chunk size (PDF): 500 tokens, 50 overlap
- BM25 candidates: 50
- Qdrant candidates: 50
- After RRF: 20
- After cross-encoder: 10
- LLM context window: 1024-4096 tokens
- JWT expiry: 1440 minutes (24 hours)
- Whisper chunking threshold: 600 seconds (10 min)
- Transcription timeout: 3600 seconds (60 min)
- Leitner boxes: 1-5 (1/3/7/14/30 days)
- Max password length: 72 bytes (bcrypt limit)

## Common Exam Topics
1. Why RAG over fine-tuning? — No expensive training, always uses latest documents, accurate citations
2. Why dual database? — PostgreSQL for relational, Qdrant for vector search; each optimized for its purpose
3. Why hybrid search? — BM25 for exact terms, dense for semantic; combined = better recall
4. Privacy advantage — All models run locally, data never leaves machine
5. Leitner vs regular flashcards — Spaced repetition scientifically proven to improve long-term retention
6. HyDE advantage — Short query → long hypothetical answer → better semantic matching
7. Cross-encoder advantage — Sees query+doc together → more accurate than bi-encoder similarity

## Exam-Ready 30-Second Project Description
"DM-RSCE is an AI research assistant that lets users upload PDFs or YouTube URLs and ask questions in natural language. It uses a RAG pipeline with hybrid search combining Qdrant vector search and BM25 to retrieve relevant content, which is then fed to a locally-running Llama 3.1 8B model for answer generation. It also generates summaries and study aids like flashcards using the Leitner spaced repetition system and adaptive MCQ quizzes. All AI processing is done locally using GGUF quantized models, ensuring complete privacy."



---


# 19 -- One-Page Cheat Sheet

## PROJECT: DM-RSCE (Dynamic Multi-Modal Research Synthesis and Content Enrichment)

### WHAT IT DOES
AI research assistant: chat with PDFs + YouTube videos. Local LLM, no cloud.

### STACK
Frontend: Next.js 15, TypeScript, Tailwind, Framer Motion, Zustand, Axios
Backend: FastAPI, Python, SQLAlchemy, PostgreSQL, Qdrant
AI: Llama 3.1 8B (GGUF), Whisper ASR, SentenceTransformers, MeloTTS, CrossEncoder

### AUTH FLOW
Signup -> bcrypt hash -> DB | Login -> bcrypt verify -> JWT (HS256, 24h) -> cookie | Request -> cookie -> Bearer header -> decode_token() -> DB lookup -> User obj

### PDF PIPELINE
Upload -> PyMuPDF extract -> chunk(500 tok, 50 overlap) -> embed(384-dim) -> Qdrant store

### YOUTUBE PIPELINE
URL -> extract ID -> yt-dlp MP3 -> FFmpeg WAV(16kHz) -> Whisper transcribe -> chunk(time-based) -> embed -> Qdrant store

### RAG PIPELINE (8 STEPS)
1. HyDE: LLM hypothetical answer -> embed
2. Embed query (384-dim SentenceTransformer)
3. Qdrant dense search (cosine, top 50)
4. BM25 sparse search (DB chunks, top 50)
5. RRF fusion: 1/(k+rank), k=60 (top 20)
6. CrossEncoder rerank: ms-marco-MiniLM (top 10)
7. Context compress (remove redundancy)
8. Token budget optimization
Then: format Llama3.1 prompt -> LLM generate -> return answer + citations

### STUDY AIDS
Flashcards: LLM generates Q&A pairs, Leitner spaced repetition (boxes 1-5: 1/3/7/14/30 days)
Quiz: LLM generates MCQ, adaptive difficulty (score>=80% -> hard, >=50% -> medium, <50% -> easy)
Concept Map: LLM extracts nodes+edges as JSON -> React Flow renders

### KEY NUMBERS
Embedding dim: 384 | Chunk size: 500 tok, 50 overlap | BM25 candidates: 50 | Qdrant candidates: 50 | After RRF: 20 | After rerank: 10 | LLM context: 1024-4096 | JWT expiry: 1440 min

### DATABASE
PostgreSQL tables: users, workspaces, youtube_videos, youtube_transcripts, youtube_transcript_chunks, pdf_documents, pdf_chunks, query_logs, summary_logs, study_flashcards, quiz_sessions, quiz_questions, concept_nodes, concept_edges
Qdrant collections: pdf_documents (384-dim cosine) | youtube_transcripts (384-dim cosine)

### DESIGN PATTERNS
Singleton: all ML models | Dependency Injection: FastAPI Depends() | Repository: crud_pdf.py | Pipeline: YouTube processing | Context Object: AppContext.tsx

### KEY ALGORITHMS
BM25Okapi: TF-IDF lexical ranking | Cosine similarity: vector matching | RRF: rank fusion = sum(1/(k+rank)) | MMR: relevance - diversity_weight*(1-diversity) | HNSW: O(log N) ANN search | Leitner: spaced repetition review scheduling

### WHY LOCAL LLM?
Privacy: no cloud, no data leakage | No API costs | Offline capable | GGUF Q4_K_M: 4.5GB, runs on CPU

### WHY HYBRID SEARCH?
BM25 catches exact keywords. Dense catches semantic meaning. Combined = better recall than either alone.

### WHY HyDE?
Short user query -> hypothetical full answer -> embed -> better match to document chunks (same domain language)

### COMMON VIVA ANSWERS
RAG vs fine-tuning: RAG uses actual documents (accurate, citable), no expensive training needed
Dual DB: PostgreSQL for relations/ACID, Qdrant for ANN vector search - each does what its designed for
JWT stateless: no server session store, scales horizontally, token verified by signature
bcrypt: one-way, random salt per password, rainbow tables fail, 72 byte limit enforced
CORS: only whitelisted origins allowed, adds Access-Control headers, preflight OPTIONS handled



---


