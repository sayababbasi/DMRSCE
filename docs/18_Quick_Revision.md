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
