# Figure 5.17: Entity-Relationship Diagram of the D-MRSCE Database

The D-MRSCE system utilizes a Hybrid Database Architecture, separating complex high-dimensional semantic search operations from traditional metadata management. The Entity-Relationship Diagram modeled below strictly maps the tabular storage configurations, attributes, and foreign-key relational dependencies defined within the PostgreSQL metadata layer via the SQLAlchemy ORM.

## Entity-Relationship Diagram Model

```mermaid
erDiagram
    %% Entities
    USERS {
        int id PK
        string username
        string email
        string hashed_password
        boolean is_active
        boolean is_admin
    }

    PDF_DOCUMENTS {
        int id PK
        int user_id FK
        string filename
        string file_path
        int total_pages
        string status
    }

    YOUTUBE_VIDEOS {
        int id PK
        int user_id FK
        string video_id
        string video_url
        string title
        int duration_seconds
        boolean is_transcribed
        boolean is_indexed
    }

    YOUTUBE_QA_HISTORY {
        int id PK
        int user_id FK
        int video_id FK
        text question
        text answer
        jsonb sources
    }

    %% Relationships
    USERS ||--o{ PDF_DOCUMENTS : "uploads"
    USERS ||--o{ YOUTUBE_VIDEOS : "imports"
    USERS ||--o{ YOUTUBE_QA_HISTORY : "asks"
    YOUTUBE_VIDEOS ||--o{ YOUTUBE_QA_HISTORY : "contextualizes"
```

## Detailed Database Schema Instructions

Based exclusively on the system's Data Design Specification, the relational dependencies strictly isolate user activity to enforce multi-tenant security:

1. **`USERS` Schema**
   - The master entity representing securely authenticated individuals.
   - Holds the primary mathematical identifier (`id PK`), user credentials (`email`, `hashed_password`), and routing privileges (`is_active`, `is_admin`).
   - Establishes a "One-to-Many" mapping (`||--o{`) to all documents, video imports, and chat interactions, ensuring absolute ownership over associated datasets.

2. **`PDF_DOCUMENTS` Schema**
   - Stores metadata tracking static document ingestion.
   - Tied strictly back to the `USERS` schema via the `user_id` Foreign Key (`FK`).
   - Monitors physical file pointers (`file_path`), parser states (`total_pages`), and tracks the ongoing execution state of the PyMuPDF engine (`status`).

3. **`YOUTUBE_VIDEOS` Schema**
   - Tracks the ingestion of multimodal audio streams.
   - Connected strictly to the `USERS` schema via the `user_id` Foreign Key (`FK`).
   - Maintains the absolute HTTP paths (`video_url`) and specific alphanumeric hashes (`video_id`).
   - Utilizes critical boolean flags (`is_transcribed`, `is_indexed`) to confirm when the OpenAI Whisper and Sentence-Transformer asynchronous tasks conclude.

4. **`YOUTUBE_QA_HISTORY` Schema**
   - Archives the user's conversational history logs to provide contextual session memory.
   - Uniquely relies on dual Foreign Keys:
     - `user_id FK`: Maps the interaction specifically to the authenticated user issuing the generative prompt.
     - `video_id FK`: Maps the `answer` to the exact media file that "contextualizes" the inference.
   - Stores the raw text `question`, the generated `answer`, and the mathematically verified provenance payload mapping back to Qdrant inside a serialized `JSONB` array (`sources`).
