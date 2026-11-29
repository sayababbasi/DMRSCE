# D-MRSCE Project Analysis Report

Welcome to the comprehensive analysis of your Final Year Project (FYP): **D-MRSCE (Document Multi-source Retrieval, Summarization & Chat Engine)**. 

This analysis details the architecture, file organization, processing pipelines, system status, and potential optimizations of the codebase.

---

## 🛠️ Core Technology Stack

The application is structured as a modern, decoupled **monorepo** containing a Next.js frontend, a FastAPI backend, vector and relational databases, and a local machine learning model suite.

```mermaid
graph TD
    subgraph Frontend [Next.js App Client]
        A[Next.js Client UI] -->|Axios REST Requests| B[Auth / API Services]
    end

    subgraph Backend [FastAPI Server]
        B -->|HTTP Routes| C[FastAPI Routers]
        C -->|User & Document Metadata| D[SQLAlchemy ORM]
        C -->|PDF Parsing & Embeddings| E[PDF Pipeline]
        C -->|Video & Speech Transcription| F[ASR Pipeline]
        C -->|Query Inference| G[Llama-3.1 GGUF Engine]
    end

    subgraph Storage [Databases]
        D -->|Relational Queries| H[PostgreSQL DB]
        E -->|Dense Vector Indexing| I[Qdrant Vector DB]
        G -->|Retrieves Relevant Context| I
    end

    subgraph LocalML [ML Models Suite]
        E -->|Generates Embeddings| J[Sentence-Transformers]
        F -->|Audio Transcription| K[Whisper Tiny]
        C -->|Text-to-Speech| L[gTTS / Google TTS]
    end
```

### 1. Frontend
* **Core**: Next.js 13/14 App Router with React and TypeScript.
* **Styling**: Tailwind CSS for responsive and premium layout design.
* **State & Animation**: Framer Motion for micro-interactions/gradients and custom Context API (`AppContext.tsx`) for session state.
* **Orchestration**: Axios services for communication with the REST backend.

### 2. Backend
* **Core**: FastAPI (Python) for asynchronous endpoint handling and validation.
* **ORM**: SQLAlchemy with PostgreSQL connection drivers.
* **Authentication**: JWT Bearer token authentication with bcrypt password hashing.

### 3. Databases
* **PostgreSQL**: Stores structured relations (e.g., users, document records, query logs, metadata).
* **Qdrant**: High-performance vector database to store document chunk embeddings and support semantic similarity search.

### 4. ML Stack & Models
* **LLM Engine**: `Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf` (~4.6GB), loaded using `llama-cpp-python` with optimized context-window adjustments (up to 2048 tokens).
* **Embeddings**: `Sentence-Transformers` (`paraphrase-multilingual-MiniLM-L12-v2`, ~298MB) to build high-quality semantic representations of PDF text.
* **ASR (Speech-to-Text)**: `Whisper` (`tiny.pt`, ~73MB) for audio transcription.
* **TTS (Text-to-Speech)**: `gTTS` (Google Text-To-Speech) as an online speech synthesis fallback.

---

## 📂 Directory Structure

Here is a map of the primary codebase directory:

```
D-MRSCE/
├── backend/                       # FastAPI Server Application
│   ├── main.py                    # Server Entrypoint
│   ├── requirements.txt           # Production dependencies
│   ├── app/
│   │   ├── api/                   # REST API Routers (auth, chat, pdf_qa, speech, summarize, yt_qa)
│   │   ├── core/                  # Core configurations & utilities
│   │   ├── db/                    # DB schemas & database clients (Postgres & Qdrant)
│   │   ├── ml/                    # Machine Learning modules
│   │   │   ├── embeddings/        # Embedding models
│   │   │   ├── llm/               # LLM runner & prompts
│   │   │   ├── pdf/               # PDF parsers & chunkers
│   │   │   ├── rag/               # Retrieval & context optimizer
│   │   │   └── youtube/           # YouTube audio downloader & ASR
│   │   └── security/              # Auth & JWT helpers
│   └── tests/                     # Unit and Integration test scripts
│
├── frontend/                      # Next.js UI Application
│   ├── app/                       # App Router pages (layout, globals, auth, dashboard)
│   ├── components/                # Modular UI Elements (chat, upload, audio)
│   ├── contexts/                  # React state management
│   ├── services/                  # API client handlers
│   └── tailwind.config.js         # Styling config
│
├── models/                        # Local weights storage (GGUF, Whisper, Embeddings)
├── data/                          # Upload storage (temp files, transcripts, pdfs)
├── deployment/                    # Containerization config (Nginx, Dockerfiles, setup scripts)
└── env/                           # Environment files (.env configs)
```

---

## 🔄 Core Workflows & Pipelines

### 1. RAG (Retrieval-Augmented Generation) Pipeline
This process powers the **PDF Q&A** feature, ensuring factual responses based only on the uploaded documents.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant FE as Frontend
    participant BE as FastAPI Backend
    participant Qdrant as Qdrant DB
    participant LLM as Llama-3.1 Engine

    User->>FE: Upload PDF
    FE->>BE: POST /api/pdf/upload
    Note over BE: 1. Extract text (PyMuPDF)<br/>2. Chunk text (500 chars)<br/>3. Compute Embeddings (MiniLM)
    BE->>Qdrant: Index vector chunks
    BE->>FE: Upload Response (ID)

    User->>FE: Ask question ("What is X?")
    FE->>BE: POST /api/pdf/ask
    Note over BE: Embed question
    BE->>Qdrant: Search (Top K similarity)
    Qdrant-->>BE: Return raw chunks
    Note over BE: 1. Rerank results<br/>2. Context optimization
    BE->>LLM: Inference (Optimized prompt)
    LLM-->>BE: Generate answer + citations
    BE->>FE: Send response
    FE-->>User: Display answer with sources
```

### 2. Multimedia / YouTube Processing
Allows users to summarize and query video content without having to watch it.
1. **URL Input**: User provides a YouTube video link.
2. **Audio Extraction**: The backend downloads the audio track in a compressed format.
3. **ASR (Automatic Speech Recognition)**: Audio is transcribed using the local Whisper model.
4. **LLM Summarization**: Llama-3.1 processes the text transcript and formats summaries (Short/Medium/Detailed) or answers questions about the video.

---

## 🟢 Operational Status

Based on verification reports, the system is **Fully Operational**:

* **Relational database** connects successfully, and user administration credentials (`admin` / `admin123`) have been initialized.
* **ML Models** are downloaded and validated in `/models/`:
  - **Llama-3.1 GGUF**: Loaded and running with optimized CPU parameters (6 threads, context window auto-adjusted to 2048 for QA accuracy).
  - **Sentence-Transformers**: Clean `paraphrase-multilingual-MiniLM-L12-v2` weights present.
  - **Whisper**: `tiny.pt` transcription weights are verified.
* **Services**: Frontend, Backend, PostgreSQL, and Qdrant are fully integrated via Docker Compose.

---

## 🚀 Optimization & Enhancement Recommendations

To further elevate your project for presentations and production:

### 1. Hardware Acceleration (GPU Mode)
Currently, Llama-3.1 runs entirely on the **CPU** (taking 15–30 seconds for medium-sized summaries). 
* **Action**: If you have an NVIDIA GPU, install CUDA dependencies and configure `LLAMA_N_GPU_LAYERS=35` inside the `.env` settings to offload layers to the GPU, speeding up inferences by **10x to 50x**.

### 2. Upgrade ASR Transcription Quality
The current Whisper model is `tiny` (~73 MB), which is fast but prone to transcription errors, especially with non-native accents or technical jargon.
* **Action**: Upgrade to the `base` (~140 MB) or `small` (~460 MB) model to improve transcription accuracy significantly while keeping CPU latency manageable.

### 3. Native Offline Text-to-Speech (TTS)
The project currently falls back to `gTTS` (Google TTS), which relies on internet connectivity and has a robotic online tone.
* **Action**: Complete the integration of a offline TTS model like **MeloTTS** or **Bark** inside `/models/bark/` to make the application 100% private and offline-capable, yielding a higher-quality, natural-sounding voice.

### 4. Vector Database Backup/Migration
* Ensure that the Qdrant volume in `docker-compose.yml` mounts local storage properly so indexed PDF documents persist across container restarts.
