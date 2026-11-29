# High-Level Architecture Diagram

```mermaid
graph TD
    %% Frontend Level
    subgraph Frontend [Client Tier]
        UI[Next.js React UI]
        State[Zustand State Management]
        Axios[API Client / Axios]
        UI --> State
        UI <--> Axios
    end

    %% Backend Level
    subgraph Backend [Server Tier / FastAPI]
        Router[FastAPI Routers]
        Auth[Authentication - JWT]
        PDF_Proc[PDF Processor - PyMuPDF]
        YT_Proc[YouTube Processor - yt-dlp]
        STT[Speech to Text - Whisper]
        TTS[Text to Speech - MeloTTS]
        LLM[LLM Engine - LLaMA 3.1]
        RAG[RAG Pipeline - SentenceTransformers]
        
        Router --> Auth
        Router --> PDF_Proc
        Router --> YT_Proc
        Router --> STT
        Router --> TTS
        Router --> LLM
        Router --> RAG
    end

    %% Database Level
    subgraph Database [Data Tier]
        PG[(PostgreSQL - SQLAlchemy)]
        QD[(Qdrant - Vector DB)]
        Storage[(Local File System / Volumes)]
    end

    %% Connections
    Axios -- REST API / JSON --> Router
    
    Auth --> PG
    PDF_Proc --> Storage
    YT_Proc --> Storage
    
    RAG --> QD
    RAG --> LLM
    
    PG -.-> Storage
    QD -.-> Storage
```
