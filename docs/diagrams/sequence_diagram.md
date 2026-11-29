# Sequence Diagram: RAG Chat Flow

```mermaid
sequenceDiagram
    actor User
    participant Frontend as Next.js Frontend
    participant Backend as FastAPI Backend
    participant Qdrant as Qdrant (Vector DB)
    participant LLM as LLaMA 3.1 Model
    participant PG as PostgreSQL (DB)

    User->>Frontend: Enters Question (e.g. "Summarize main points")
    Frontend->>Backend: POST /api/yt_qa/ask
    
    Backend->>Backend: Generate query embedding via SentenceTransformers
    
    Backend->>Qdrant: Search vector space with query embedding
    Qdrant-->>Backend: Return top-k matching chunks (context)
    
    Backend->>LLM: Construct prompt (System msg + Context chunks + Question)
    LLM-->>Backend: Stream / Return generated answer
    
    Backend->>PG: Save QA to History (YouTubeQAHistory)
    PG-->>Backend: Success
    
    Backend-->>Frontend: Return AI Answer & Sources
    Frontend-->>User: Display response in UI
```
