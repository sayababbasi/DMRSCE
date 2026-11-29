# Figure 5.9: REST API Architecture of the Deep Multimodal Retrieval Summarization Chat Engine (DMRSCE)

The REST API Architecture outlines the exact routing logic defined within the `FastAPI` backend application. It models how asynchronous HTTP/JSON requests from the client frontend are validated, authenticated via JWT, and intelligently routed to specialized endpoint modules to ensure strict Separation of Concerns.

## REST API Architecture Model

```mermaid
graph TD
    %% Styling
    classDef client fill:#e1bee7,stroke:#8e44ad,stroke-width:2px;
    classDef gateway fill:#bbdefb,stroke:#2980b9,stroke-width:2px;
    classDef router fill:#ffe0b2,stroke:#f39c12,stroke-width:2px;
    classDef service fill:#c8e6c9,stroke:#27ae60,stroke-width:2px;

    Client[Next.js Frontend Client]:::client
    API_Gateway[FastAPI Main Application / Uvicorn]:::gateway

    %% Primary Endpoints
    Auth[Auth Router: /api/auth]:::router
    PDF[PDF Router: /api/pdf]:::router
    YT[YouTube Router: /api/youtube]:::router
    Speech[Speech Router: /api/speech]:::router
    Summarize[Summarize Router: /api/summarize]:::router
    Workspace[Workspace Router: /api/workspaces]:::router
    Analytics[Analytics Router: /api/analytics]:::router
    Study[Study Router: /api/study]:::router
    Code[Code Router: /api/code]:::router
    Admin[Admin Router: /api/admin]:::router

    %% External Systems/Services
    DB[(PostgreSQL Database)]:::service
    Qdrant[(Qdrant Vector DB)]:::service
    LocalAI[Local AI Compute Engine]:::service

    %% Flow
    Client -->|HTTP / JSON Payloads| API_Gateway
    
    API_Gateway --> Auth
    API_Gateway --> PDF
    API_Gateway --> YT
    API_Gateway --> Speech
    API_Gateway --> Summarize
    API_Gateway --> Workspace
    API_Gateway --> Analytics
    API_Gateway --> Study
    API_Gateway --> Code
    API_Gateway --> Admin

    Auth -->|JWT Authentication| DB
    Admin -->|Manage| DB
    Workspace -->|Organize| DB
    Analytics -->|Log| DB
    
    PDF -->|Ingest & QA| LocalAI
    YT -->|Ingest & QA| LocalAI
    Summarize -->|Generative Inference| LocalAI
    Speech -->|MeloTTS Synthesis| LocalAI
    Code -->|Code Processing| LocalAI
    Study -->|Study Path Processing| LocalAI

    LocalAI <-->|Store / Retrieve Vectors| Qdrant
```

## Detailed Endpoint Routing Instructions

Based strictly on the routing logic defined in `main.py`, the `FastAPI` backend orchestrates client requests via the following modular routers:

1. **`API_Gateway` (Main Application)**
   - Configured with `CORSMiddleware` to safely accept frontend cross-origin requests.
   - Automatically handles Swagger UI documentation generation, securing protected endpoints with `BearerAuth`.

2. **`Auth Router` (`auth.py`)**
   - Handles public endpoints for user registration and `JWT` token generation (`/api/auth/login`).
   - Verifies the cryptographic hashes against the PostgreSQL Database.

3. **Multimodal Ingestion & QA Routers (`pdf_qa.py`, `yt_qa.py`)**
   - **PDF Router**: Exposes endpoints specifically built to accept raw binary `.pdf` uploads, triggering PyMuPDF parsing and semantic chunking.
   - **YouTube Router**: Exposes endpoints to ingest YouTube URL strings, triggering asynchronous `yt-dlp` media extraction and Whisper ASR transcription.
   - Both routers coordinate heavily with the `Local AI Compute Engine` (Sentence-Transformers) and the `Qdrant Vector DB`.

4. **Generation Routers (`speech.py`, `summarize.py`)**
   - **Speech Router**: Routes requests to process LLaMA-generated text into spoken audio `.wav` files via the `MeloTTS` service.
   - **Summarize Router**: Dedicated to explicit summarization endpoints, leveraging LLaMA 3.1 to generate analytical overviews of selected documents.

5. **Utility Routers (`workspace.py`, `analytics.py`, `study.py`, `code.py`, `admin.py`)**
   - Modular endpoints isolating specific application behaviors such as analytics tracking, secure administrative controls, code processing features, and workspace organization mappings tied directly to the PostgreSQL ORM (`SQLAlchemy`).
