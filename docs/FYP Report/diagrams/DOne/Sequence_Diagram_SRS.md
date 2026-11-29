# Figure 4.3: Sequence Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Software Requirements Specification (SRS) Sequence Diagram models the high-level, overarching interaction between the End-User and the primary functional boundaries of the system. It tracks the exact chronological order of messages passed during a complete session lifecycle, including multimodal ingestion, external network calls, and localized AI inference.

## SRS Sequence Diagram Model

```mermaid
sequenceDiagram
    autonumber
    
    %% Participants
    actor User as End-User
    participant UI as Next.js SPA (Frontend)
    participant API as FastAPI Orchestrator (Backend)
    participant AI as Local AI / Vector Engines
    participant YT as Public YouTube Servers
    
    %% Authentication
    User->>UI: Input Credentials
    UI->>API: Request Authentication
    API-->>UI: Return Secure JWT Session Token
    
    %% Ingestion Flow
    User->>UI: Uploads PDF Document OR Pastes Media URL
    UI->>API: Transmits Data Payload (File / String)
    
    %% Conditional Branching for Modality
    alt Modality is YouTube URL
        API->>YT: Execute HTTP Request for Audio Stream
        YT-->>API: Return .m4a Raw Audio File
        API->>AI: Trigger OpenAI Whisper (ASR)
        AI-->>API: Return Timestamped Text Transcript
    else Modality is PDF File
        API->>API: Extract Raw Text Array via PyMuPDF
    end
    
    %% Vectorization
    API->>AI: Request Chunking & Semantic Vectorization
    AI-->>API: Confirm Vectors Persisted to Database
    API-->>UI: Update Client Dashboard: "Media Indexed"
    
    %% Query Flow
    User->>UI: Submits Analytical Query regarding Indexed Media
    UI->>API: Transmit Natural Language String
    API->>AI: Request RAG Inference (Retrieval + LLaMA)
    AI-->>API: Stream Generated Text Tokens
    
    %% Output
    API-->>UI: Return Formatted Markdown Response
    
    opt User Requests Audio Output
        UI->>API: Request TTS Synthesis
        API->>AI: Trigger MeloTTS Engine
        AI-->>API: Return Encoded .WAV File
        API-->>UI: Stream Audio File for Playback
    end
```

## Detailed Chronological Instructions

Based on the functional requirements defined in `Section 4.2.2 Product Functions`, the system strictly follows this chronological execution order to fulfill the user's cognitive requests:

1. **Authentication (Steps 1-3)**
   - The user must first authenticate. The Next.js frontend transmits credentials to the FastAPI backend, which issues a secure JSON Web Token (JWT) to track the user's specific context and uploaded files securely.

2. **Multimodal Ingestion (Steps 4-10)**
   - The user initiates the session by passing unstructured data (PDFs or URLs) to the system.
   - **The Conditional `alt` Block:** The orchestrator mathematically splits the processing logic based on the data type. YouTube URLs force the backend to reach out to the external `Public YouTube Servers` to pull audio, which is then passed to the local AI engines for transcription. PDF files bypass the external network entirely and are parsed locally.

3. **Vector Persistence (Steps 11-13)**
   - Once all modalities are converted to a unified text format, the backend instructs the AI modules to construct 384-dimensional arrays. Once safely indexed, the backend alerts the frontend that the system is ready for questioning.

4. **Retrieval-Augmented Generation (Steps 14-17)**
   - The user submits their specific question. The FastAPI backend delegates the heavy cognitive computation entirely to the local AI engines (Qdrant for search, LLaMA 3.1 for synthesis), returning the factual textual output.

5. **Auditory Output (Steps 18-21)**
   - **The Optional `opt` Block:** If the user clicked the specific TTS trigger button, an optional sub-routine executes where the synthesized text is passed back into the AI engines to generate a human-sounding `.wav` file, satisfying the requirement for multimodal output.
