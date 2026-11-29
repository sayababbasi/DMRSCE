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
