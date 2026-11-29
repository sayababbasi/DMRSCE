# 01 -- Architecture

## High-Level Architecture

DMRSCE follows a 3-tier architecture:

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
