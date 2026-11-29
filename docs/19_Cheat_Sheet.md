# 19 -- One-Page Cheat Sheet

## PROJECT: DM-RSCE (Deep Multi-Modal Retreval summarization and Chat Engine)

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
