# FYP-DMRSCE Final Presentation
> **Dynamic Multi-Modal Research Synthesis & Content Enrichment**  
> Final Year Project — BSCS 2026

---

## Slide Index

| # | Slide |
|---|-------|
| 1 | [Introduction / Title](#slide-1--introduction) |
| 2 | [Problem Statement](#slide-2--problem-statement) |
| 3 | [Project Objectives](#slide-3--project-objectives) |
| 4 | [Key Features at a Glance](#slide-4--key-features-at-a-glance) |
| 5 | [System Architecture](#slide-5--system-architecture) |
| 6 | [8-Step RAG Pipeline](#slide-6--8-step-rag-pipeline) |
| 7 | [Technology Stack](#slide-7--technology-stack) |
| 8 | [New Features & Innovations](#slide-8--new-features--innovations) |
| 9 | [RAG Pipeline — Deep Dive](#slide-9--rag-pipeline--deep-dive) |
| 10 | [Study Module](#slide-10--study-module) |
| 11 | [Speech Module (ASR + TTS)](#slide-11--speech-module-asr--tts) |
| 12 | [Implementation Details](#slide-12--implementation-details) |
| 13 | [Conclusion & Future Work](#slide-13--conclusion--future-work) |

---

## Slide 1 — Introduction
> *Slide 1 of 13 · Title / Intro*

# DM-RSCE
## Dynamic Multi-Modal Research Synthesis & Content Enrichment

> An AI-powered, fully offline research assistant that lets users chat with PDFs & YouTube videos
> using local Large Language Models — **no cloud, no data leaks, complete privacy.**

---

| Icon | Highlight |
|------|-----------|
| 🔒 | **100% Offline / Private** — all AI runs on your machine |
| 🧠 | **Llama 3.1 8B LLM** — local GGUF inference (Q4_K_M) |
| 📄 | **PDF + YouTube Q&A** — natural language search over content |
| 🎙️ | **Voice In / Voice Out** — Whisper ASR + MeloTTS |
| 📚 | **Smart Study Aids** — Flashcards, Quizzes, Concept Maps |

---

**Presented by:** Saqib Babbasi · BSCS Final Year · 2026

---

## Slide 2 — Problem Statement
> *Slide 2 of 13 · Why does DM-RSCE need to exist?*

### What problems are students & researchers facing?

---

### 01 · Information Overload
> PDFs and lecture videos contain vast knowledge that takes hours to read or watch manually. There is no intelligent way to extract exactly what you need.

### 02 · No Intelligent Search
> Traditional keyword search misses semantic meaning. Users receive irrelevant results when the exact keywords don't appear in the document.

### 03 · Privacy Concerns
> Cloud AI tools such as ChatGPT and Gemini upload your private documents and research to external servers — a major concern for academics and professionals.

### 04 · Passive Learning
> No interactive tools exist to test understanding of uploaded content. Learning remains passive — just reading or watching without active recall.

### 05 · Accessibility Barriers
> Multilingual content (English / Urdu) is hard to process uniformly. There is no voice-first interaction for accessibility needs.

---

> [!IMPORTANT]
> **DM-RSCE solves all five problems** with a single, fully local, privacy-first AI system.

---

## Slide 3 — Project Objectives
> *Slide 3 of 13 · 8 core goals driving DM-RSCE*

| # | Objective |
|---|-----------|
| **01** | Build a **Retrieval-Augmented Generation (RAG) pipeline** for PDF and YouTube content |
| **02** | Run **Llama 3.1 8B locally** (GGUF Q4_K_M format) for completely private offline inference |
| **03** | Implement **OpenAI Whisper ASR** for YouTube audio transcription and voice queries |
| **04** | Implement **MeloTTS** for multilingual, multi-speaker text-to-speech output |
| **05** | Build **Hybrid Search** (Dense Vector + BM25) with **Reciprocal Rank Fusion** for best recall |
| **06** | Add **Study Aids** — Flashcards (Leitner system), MCQ Quizzes, Concept Maps |
| **07** | Provide a **Workspace system** to group multiple PDFs + videos for unified multi-source Q&A |
| **08** | Expose full functionality via a modern **Next.js 15 + TypeScript** frontend |

---

> [!NOTE]
> All objectives are implemented. The system runs 100% offline — zero external API calls.

---

## Slide 4 — Key Features at a Glance
> *Slide 4 of 13 · What DM-RSCE can do for you*

| Feature | Description |
|---------|-------------|
| 📄 **PDF Q&A** | Upload any PDF, ask natural-language questions via RAG pipeline |
| 🎥 **YouTube Q&A** | Paste a YouTube URL, auto-transcribe with Whisper, then chat with the video |
| 📝 **Summarization** | Generate Short / Medium / Detailed summaries with extracted key points |
| 🎴 **Flashcards** | Leitner-based spaced repetition — AI-generated front/back card pairs |
| 📋 **MCQ Quiz** | Adaptive difficulty MCQ quizzes with 4 options + explanation per question |
| 🗺️ **Concept Maps** | Visual knowledge graphs linking key concepts from your content |
| 🎙️ **Speech-to-Text** | Record audio queries — transcribed by Whisper ASR, used as chat input |
| 🔊 **Text-to-Speech** | Listen to AI-generated answers via MeloTTS multi-speaker synthesis |
| 🗂️ **Workspaces** | Group multiple PDFs + videos for unified multi-source Q&A sessions |
| 🔐 **Auth & Privacy** | JWT-based authentication + all AI models run locally — zero cloud data sharing |
| 📊 **Admin Dashboard** | System-wide analytics, user management, latency stats per endpoint |
| 🤖 **RAG Pipeline** | Full 8-step advanced retrieval: HyDE → Embed → Dense → BM25 → RRF → Rerank → Compress → Optimize |

---

## Slide 5 — System Architecture
> *Slide 5 of 13 · 3-Tier Client → Server → Data architecture*

```
+----------------------------------------------------------------------+
|                    TIER 1 — FRONTEND                                  |
|              Next.js 15  ·  TypeScript  ·  Tailwind CSS               |
|  +------------+  +--------------+  +-----------+  +--------------+   |
|  | Auth Pages |  |  Dashboard   |  |  Chat UI  |  | Voice Rec.   |   |
|  +------------+  +--------------+  +-----------+  +--------------+   |
|         Zustand State  ·  Framer Motion  ·  Axios HTTP Client         |
+-----------------------------+----------------------------------------+
                              |  REST API · JWT Bearer Token · JSON
+-----------------------------v----------------------------------------+
|                    TIER 2 — BACKEND                                   |
|                 FastAPI  ·  Python 3.10+  ·  Async                    |
|  +----------+  +----------+  +----------+  +----------+  +-------+   |
|  | Auth API |  | PDF API  |  |  YT API  |  | Speech   |  | Study |   |
|  +----------+  +----------+  +----------+  +----------+  +-------+   |
|        +------------------------------------------------------+       |
|        |       ML LAYER  (RAG · LLM · Embeddings)             |       |
|        |  Llama 3.1 8B · Whisper · MeloTTS · CrossEncoder     |       |
|        +------------------------------------------------------+       |
+-----------------------------+----------------------------------------+
                              |  SQLAlchemy ORM · Qdrant Python Client
+-----------------------------v----------------------------------------+
|                    TIER 3 — DATA                                       |
|  +-------------------------+     +--------------------------------+   |
|  |   PostgreSQL 15+         |     |         Qdrant 1.12            |   |
|  |  Users · Documents       |     |  pdf_vectors · yt_vectors      |   |
|  |  History · Study Aids    |     |  384-dim embeddings · ANN      |   |
|  +-------------------------+     +--------------------------------+   |
+----------------------------------------------------------------------+
```

### Module Breakdown

| Layer | Key Files |
|-------|-----------|
| **API Routes** | `auth.py`, `pdf_qa.py`, `yt_qa.py`, `speech.py`, `study.py`, `workspace.py` |
| **ML / RAG** | `retrieval_engine.py`, `hybrid_search.py`, `cross_reranker.py`, `hyde.py`, `compressor.py` |
| **LLM** | `llama_runner.py`, `qa_chain.py`, `prompt_templates.py`, `summarization_engine.py` |
| **Database** | `models.py`, `postgres.py`, `qdrant_client.py`, `crud_pdf.py` |
| **Speech** | `whisper_infer.py`, `tts_melo.py` |

---

## Slide 6 — 8-Step RAG Pipeline
> *Slide 6 of 13 · Retrieval-Augmented Generation — the core intelligence engine*

```
User Query
    |
    v
+-----------------------------------------------------------+
|  STEP 01 — HyDE Expansion                                 |
|  LLM generates a hypothetical answer  -->  embed it       |
|  Improves semantic vector for vague/short queries         |
+------------------------+----------------------------------+
                         |
                         v
+-----------------------------------------------------------+
|  STEP 02 — Query Embedding                                 |
|  SentenceTransformer (paraphrase-multilingual-MiniLM)     |
|  -->  384-dimensional dense vector                        |
+------------------------+----------------------------------+
                         |
           +-------------+-------------+
           v                           v
+---------------------+    +-----------------------------+
|  STEP 03            |    |  STEP 04                    |
|  Dense Search       |    |  Sparse (BM25) Search       |
|  Qdrant cosine      |    |  BM25Okapi keyword search   |
|  similarity         |    |  on all DB chunks           |
|  --> top-50 chunks  |    |  --> top-50 chunks          |
+---------------------+    +-----------------------------+
           |                           |
           +-------------+-------------+
                         v
+-----------------------------------------------------------+
|  STEP 05 — RRF Fusion                                      |
|  Reciprocal Rank Fusion: score += 1 / (60 + rank + 1)    |
|  Merges dense + sparse results  -->  top-20 combined      |
+------------------------+----------------------------------+
                         v
+-----------------------------------------------------------+
|  STEP 06 — Neural Cross-Encoder Reranking                  |
|  ms-marco-MiniLM-L-6-v2 scores every [query, chunk] pair |
|  -->  keeps top-10 most relevant chunks                   |
+------------------------+----------------------------------+
                         v
+-----------------------------------------------------------+
|  STEP 07 — Context Compression                             |
|  Sentence-level deduplication via cosine similarity       |
|  -->  removes redundant content, keeps unique sentences   |
+------------------------+----------------------------------+
                         v
+-----------------------------------------------------------+
|  STEP 08 — Context Optimization                            |
|  Token-budget enforced (max 3000 tokens)                  |
|  MMR temporal coherence applied  -->  final context ready |
+------------------------+----------------------------------+
                         v
              Llama 3.1 8B LLM  -->  Final Answer
```

---

## Slide 7 — Technology Stack
> *Slide 7 of 13 · Tools, frameworks & AI models powering DM-RSCE*

### Backend

| Technology | Version | Purpose |
|-----------|---------|---------|
| Python | 3.10+ | Core language |
| FastAPI | 0.115.5 | Async REST API framework |
| SQLAlchemy | 2.0.36 | ORM for PostgreSQL |
| PostgreSQL | 15+ | Relational database |
| Qdrant | 1.12.1 | Vector database (ANN search) |
| llama-cpp-python | 0.2.90 | Local LLM inference (GGUF) |
| Sentence-Transformers | 3.1.1 | Text embeddings (384-dim) |
| OpenAI Whisper | latest | Speech-to-Text (ASR) |
| MeloTTS | latest | Multi-speaker Text-to-Speech |
| rank-bm25 | latest | BM25 sparse keyword search |
| PyMuPDF | 1.24.10 | PDF text extraction |
| python-jose | 3.3.0 | JWT token handling |
| passlib + bcrypt | 1.7.4 | Password hashing |
| yt-dlp | 2024.12+ | YouTube audio download |

### Frontend

| Technology | Version | Purpose |
|-----------|---------|---------|
| Next.js | 15.0 | React App Router framework |
| TypeScript | 5.3.3 | Type-safe JavaScript |
| Tailwind CSS | 3.3.6 | Utility-first styling |
| Framer Motion | 10.16 | UI animations |
| Zustand | 4.4.7 | Client state management |
| Axios | 1.6.2 | HTTP client |

### AI Models (Local — No Cloud)

| Model | Size | Role |
|-------|------|------|
| Llama 3.1 8B (Q4_K_M GGUF) | ~4.5 GB | LLM inference — Q&A, summarization, study aids |
| OpenAI Whisper Base | 74M params | YouTube transcription + voice query ASR |
| paraphrase-multilingual-MiniLM-L12-v2 | ~120 MB | 384-dim text embeddings |
| ms-marco-MiniLM-L-6-v2 | ~22 MB | CrossEncoder neural reranker |
| MeloTTS VCTK | varies | Multi-speaker TTS synthesis |

---

## Slide 8 — New Features & Innovations
> *Slide 8 of 13 · Enhancements added beyond initial scope*

### HyDE Query Expansion *(New)*

**Hypothetical Document Embedding** — before embedding the user's query, the LLM first generates a hypothetical answer paragraph. That generated text is embedded instead of the raw query. This dramatically improves semantic matching for vague, short, or ambiguous queries.

---

### Neural Cross-Encoder Reranking *(New)*

After initial dense + sparse retrieval, `ms-marco-MiniLM-L-6-v2` **CrossEncoder** re-scores every `[query, chunk]` pair with fine-grained relevance — far more accurate than bi-encoder similarity alone. Irrelevant chunks are cut before the LLM call, reducing hallucination.

---

### Reciprocal Rank Fusion — RRF *(New)*

Hybrid retrieval combines **BM25 sparse** (exact keyword match) + **Qdrant dense** (semantic similarity). Merged via RRF formula: `score += 1 / (k + rank + 1)` where k=60. Consistently outperforms single-modality retrieval by 8–12% on recall.

---

### Multi-Source Workspaces *(New)*

Users create a **Workspace** grouping multiple PDFs + YouTube videos under one session. A single Q&A query searches across all sources simultaneously — ideal for cross-document research synthesis.

---

### RAG Evaluator Module *(New)*

Built-in `evaluator.py` automatically computes **faithfulness, relevance, precision, and recall** metrics for every RAG response — enabling automated quality measurement without human annotation.

---

### Leitner Spaced Repetition System *(New)*

Flashcard system uses the **Leitner Box algorithm** — 5 boxes with review intervals of 1, 3, 7, 14, and 30 days. Correct answers advance the card to the next box; wrong answers reset to Box 1. Scientifically proven for long-term memory retention.

---

### Multilingual Support — English + Urdu *(New)*

**MeloTTS VCTK** multi-speaker synthesis + **paraphrase-multilingual-MiniLM** embeddings support English and Urdu content seamlessly — critical for Pakistani academic and professional use cases.

---

### Admin Analytics Dashboard *(New)*

Dedicated `/admin` API routes track **per-endpoint latency, user counts, document stats, query history** — giving administrators full visibility into production usage patterns and system performance bottlenecks.

---

## Slide 9 — RAG Pipeline — Deep Dive
> *Slide 9 of 13 · Component-level technical breakdown of each RAG step*

### Step 01 · HyDE Generator
**File:** `app/ml/rag/hyde.py` — `HyDEGenerator` class

```python
# Core logic
hypothetical_doc = llm.generate(
    prompt="Write a technical paragraph answering: {query}",
    temperature=0.2,
    max_tokens=256
)
query_vector = embedder.embed_text(hypothetical_doc)
# Falls back to original query on LLM failure
```

---

### Step 02 · Query Embedding + Processing
**File:** `app/ml/rag/retrieval_engine.py` — `QueryProcessor` class

- `preprocess_query()` — lowercase, strip special chars, extract keywords, detect intent
- Intent types: `explanation / how_to / reasoning / temporal / location / person / general`
- `expand_query()` — returns 3 variants: original + keyword-only + question form
- Embedding: `SentenceTransformer.encode()` → 384-dim numpy vector

---

### Step 03 · Dense Search — Qdrant
**File:** `app/db/qdrant_client.py` — `QdrantVectorStore` class

- Separate collections: `pdf_vectors` and `youtube_vectors`
- Cosine similarity search on 384-dim vectors
- Returns top-50 chunks with `similarity_score`
- Filtered by `document_id` / `video_id` / `workspace_id`

---

### Step 04 · Sparse Search — BM25
**File:** `app/ml/rag/hybrid_search.py` — `BM25Indexer` class

```python
indexer.fit(all_chunks_from_db)        # tokenize + build BM25Okapi model
results = indexer.search(query, top_k=50)  # --> sparse_score per chunk
```

---

### Step 05 · RRF Fusion
**File:** `app/ml/rag/hybrid_search.py` — `reciprocal_rank_fusion()`

```python
for rank, result in enumerate(dense_results):
    rrf_scores[result_key] += 1 / (60 + rank + 1)
for rank, result in enumerate(sparse_results):
    rrf_scores[result_key] += 1 / (60 + rank + 1)
# Merge --> sort by rrf_score --> return top-20
```

---

### Step 06 · Neural Reranking
**File:** `app/ml/rag/cross_reranker.py` — `NeuralReranker` class

```python
pairs = [[query, chunk["text"]] for chunk in top20_chunks]
scores = cross_encoder.predict(pairs)   # batch scoring
reranked = sorted(zip(scores, chunks), reverse=True)[:10]
```

---

### Step 07 · Context Compression
**File:** `app/ml/rag/compressor.py` — `ContextCompressor` class

- Splits each chunk into individual sentences
- Computes pairwise cosine similarity between sentences
- Removes sentences with similarity above threshold to already-selected ones
- Keeps only unique, high-information sentences

---

### Step 08 · Context Optimization
**File:** `app/ml/rag/retrieval_engine.py` — `ContextOptimizer` class

```python
# Sort by rerank_score descending
# Pack chunks greedily within max_tokens = 3000
# chunk["estimated_tokens"] = len(text) // 4
# Apply MMR for temporal coherence
# Return final context list --> LLM call
```

> [!TIP]
> Results are cached by MD5 hash of the query string — repeat queries skip the full pipeline.

---

## Slide 10 — Study Module
> *Slide 10 of 13 · AI-powered learning tools built into DM-RSCE*

### Flashcards — Leitner Spaced Repetition System

**Files:** `app/ml/study/study_generator.py` · `app/api/study.py`

**Generation Flow:**
1. Retrieve top 5 chunks from RAG pipeline (max 3000 chars combined)
2. Llama 3.1 prompted for JSON array of `{front, back}` pairs
3. JSON validated — both keys required
4. Cards stored in `flashcards` database table

**Leitner Review Algorithm:**

| Box Level | Review Interval |
|-----------|----------------|
| Box 1 | 1 day |
| Box 2 | 3 days |
| Box 3 | 7 days |
| Box 4 | 14 days |
| Box 5 | 30 days |

- **Correct answer** → `box_level = min(box_level + 1, 5)`
- **Wrong answer** → `box_level = 1` (reset to start)
- Tracks: `times_correct`, `next_review` (UTC datetime)

---

### MCQ Quiz — Adaptive Difficulty

**Files:** `app/ml/study/study_generator.py` · `app/api/study.py`

LLM generates JSON: `{question, options[4], correct_index, explanation}`  
Validated: exactly 4 options, `correct_index` must be in `[0, 1, 2, 3]`  
**Adaptive Mode:** analyzes `correct / total` ratio from history → adjusts difficulty

**Session Tracking:**

```
quiz_sessions  : session_id, user_id, source_id, difficulty, total_questions
quiz_questions : question_id, session_id, question_text, options, correct_index
answer_question: is_correct, correct_answers++, score = (correct/total)*100
completed_at   : set when all questions answered
```

---

### Concept Map — Knowledge Graph

**File:** `app/ml/study/study_generator.py`

```json
{
  "nodes": [{"id": "n1", "label": "Machine Learning", "description": "..."}],
  "edges": [{"source": "n1", "target": "n2", "label": "uses"}]
}
```

- LLM identifies key entities and semantic relationships from content
- Frontend renders interactive visual graph
- Validated for `nodes` + `edges` presence

---

> **Complete Study Flow:**  
> `Content (PDF/YouTube)` → `RAG Retrieval` → `Llama 3.1 LLM` → `JSON Study Material` → `Leitner Review Loop`

---

## Slide 11 — Speech Module (ASR + TTS)
> *Slide 11 of 13 · Voice-first interaction powered by Whisper & MeloTTS*

### Automatic Speech Recognition (ASR)

**File:** `app/ml/speech/whisper_infer.py`

| Property | Detail |
|----------|--------|
| **Model** | OpenAI Whisper Base (74M params) — loaded locally |
| **Fallback** | Whisper tiny (39M params) if base unavailable |
| **Long Audio** | Chunked into `WHISPER_CHUNK_LENGTH_SECONDS` segments |
| **Languages** | English + Urdu supported natively |
| **CPU Optimization** | PyTorch threads = `min(cpu_count, 6)` + MKL-DNN enabled |
| **Output** | `{segments, text, language, duration}` saved to `youtube_transcripts` table |
| **Voice Query** | `MediaRecorder (browser)` → WAV blob → Whisper → text query |

**Transcription Flow:**

```
YouTube URL
    --> yt-dlp (MP3 download)
    --> FFmpeg (WAV 16kHz mono conversion)
    --> Whisper ASR (chunked transcription)
    --> merge segments
    --> save to DB
    --> vectorize for RAG
```

---

### Text-to-Speech (TTS)

**File:** `app/ml/speech/tts_melo.py`

| Property | Detail |
|----------|--------|
| **Model** | MeloTTS VCTK — multi-speaker voice synthesis |
| **Singleton** | `get_melo_tts()` loads model once at startup |
| **Speakers** | Multiple VCTK speaker voices available |
| **Output** | WAV audio blob returned in HTTP response |
| **Frontend** | `VoicePlayer.tsx` renders audio via blob URL |
| **Use Case** | Listen to AI Q&A answers hands-free |
| **Privacy** | Zero external API — 100% on-device synthesis |

**TTS Flow:**

```
AI Answer Text --> MeloTTS Engine --> WAV bytes --> API Response --> VoicePlayer.tsx --> User hears answer
```

---

> [!NOTE]
> Both ASR and TTS run fully locally. No audio data is sent to any external server.

---

## Slide 12 — Implementation Details
> *Slide 12 of 13 · Database schema, authentication & key design decisions*

### PostgreSQL Database Tables

| Table | Key Columns |
|-------|-------------|
| `users` | `id, username, email, hashed_password, is_active, is_admin` |
| `pdf_documents` | `id, user_id, filename, file_path, page_count, created_at` |
| `pdf_chunks` | `id, document_id, text, chunk_index, page_number, embedding_dim` |
| `youtube_videos` | `id, user_id, video_id, title, duration, status, transcript_status` |
| `youtube_transcript_chunks` | `id, video_id, text, start_time, end_time, chunk_index` |
| `flashcards` | `id, user_id, source_id, front, back, box_level, times_correct, next_review` |
| `quiz_sessions` | `id, user_id, source_id, difficulty, total_questions, correct_answers, score` |
| `quiz_questions` | `id, session_id, question, options (JSONB), correct_index, explanation` |
| `query_history` | `id, user_id, source_id, query, response, latency_ms, created_at` |
| `summary_logs` | `id, user_id, source_id, summary_type, summary_text, key_points (JSONB)` |
| `workspaces` | `id, user_id, name, description, created_at` |
| `workspace_documents` | `id, workspace_id, source_type, source_id` |

---

### Authentication Flow (JWT)

```
POST /api/auth/signup  -->  hash password (bcrypt)  -->  save User record
POST /api/auth/login   -->  verify bcrypt  -->  create JWT {sub, user_id, iat, exp}
Protected routes       -->  HTTPBearer  -->  decode_token()  -->  get_current_user()
JWT payload            -->  {sub: username, user_id: int, iat: timestamp, exp: +24h}
Leeway                 -->  60 seconds tolerance on token expiry
```

---

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Local GGUF LLM** | Llama 3.1 8B Q4_K_M — user data never leaves the machine |
| **Qdrant Vector DB** | Fast ANN search; separate collections per content type (PDF vs YouTube) |
| **Hybrid Search (BM25 + Dense)** | BM25 catches exact keywords; dense catches semantics — best combined recall |
| **HyDE** | Short user queries embed poorly — hypothetical answer embeds much better |
| **CrossEncoder Reranking** | Bi-encoder retrieves fast; CrossEncoder re-scores accurately |
| **Singleton Pattern** | All ML models load once at startup — no per-request reload overhead |
| **Async + ThreadPoolExecutor** | Whisper transcription runs in thread pool — never blocks FastAPI event loop |
| **Model Lock (`_model_lock`)** | Prevents concurrent LLM access — ensures thread safety |
| **Leitner System** | Scientifically proven spaced repetition — optimizes flashcard review intervals |
| **JWT (not sessions)** | Stateless auth — horizontally scalable, no server-side session store needed |

---

## Slide 13 — Conclusion & Future Work
> *Slide 13 of 13 · What we built & where we go next*

### What We Accomplished

| # | Achievement |
|---|-------------|
| 1 | **8-step RAG pipeline** with HyDE + CrossEncoder neural reranking |
| 2 | **Fully offline system** — Llama 3.1 8B + Whisper + MeloTTS on local hardware |
| 3 | **PDF & YouTube Q&A** with hybrid BM25 + Qdrant dense vector search |
| 4 | **AI-generated study aids** — Flashcards (Leitner), MCQ Quizzes, Concept Maps |
| 5 | **Voice input (ASR) + Voice output (TTS)** for fully hands-free interaction |
| 6 | **Workspace system** — multi-source unified research across PDFs & videos |
| 7 | **Secure JWT auth** + Admin Dashboard + RAG Evaluator module |
| 8 | **Multilingual support** — English & Urdu via multilingual embeddings + MeloTTS |

---

### System Summary

```
13 API route files  ·  5 AI models (all local)  ·  12 database tables
8-step RAG pipeline  ·  384-dim embeddings  ·  Hybrid BM25 + Dense retrieval
Leitner 5-box flashcards  ·  Adaptive MCQ  ·  Multi-speaker TTS
100% offline — zero cloud API calls
```

---

### Future Roadmap

| Priority | Feature |
|----------|---------|
| HIGH | **Fine-tune Llama** on domain-specific academic datasets |
| HIGH | **OCR support** for scanned PDF images (PyTesseract) |
| MEDIUM | **Graph-based RAG** — entity linking + knowledge graph traversal |
| MEDIUM | **Mobile app** — React Native frontend for iOS/Android |
| MEDIUM | **Batch document processing** — ingest entire research library at once |
| LOW | **Real-time collaborative workspaces** — multi-user shared sessions |
| LOW | **Urdu language interface** — full frontend localization |
| LOW | **Model-agnostic LLM provider** — plug in Mistral, Phi-3, or Gemma locally |

---

> [!IMPORTANT]
> **DM-RSCE demonstrates that a complete, production-grade AI research assistant
> can be built and run 100% locally — protecting user privacy without sacrificing
> the intelligence of modern LLMs.**

---

*DM-RSCE · Dynamic Multi-Modal Research Synthesis & Content Enrichment · Final Year Project 2026*  
*Presented by: Saqib Babbasi · BSCS · 2026*
