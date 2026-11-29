# Figure 5.8: Database Schema of the Deep Multimodal Retrieval Summarization Chat Engine (DMRSCE)

The D-MRSCE system utilizes a **Hybrid Database Architecture** separating high-dimensional vector search from metadata management. The Database Schema (Entity-Relationship Diagram) modeled below maps the precise tabular storage configurations and foreign-key relational dependencies within the system's PostgreSQL metadata layer.

## Database Schema Model (Entity-Relationship Diagram)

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

## Detailed Schema Instructions

Based explicitly on the System Design Specification, the relational database tables manage metadata strictly through the SQLAlchemy ORM:

1. **`USERS` Schema**
   - The central entity representing authenticated individuals.
   - Holds the primary mathematical identifier (`id`), authentication credentials (`hashed_password`, `email`), and boolean flags granting routing privileges (`is_admin`, `is_active`).
   - Maintains a one-to-many relationship mapping absolute ownership over all document uploads, media imports, and chat interactions.

2. **`PDF_DOCUMENTS` Schema**
   - Stores metadata regarding uploaded static text documents.
   - Tied to the `USERS` schema via the `user_id` Foreign Key (`FK`).
   - Tracks file path pointers, total parsed pages extracted by PyMuPDF, and the ongoing cognitive processing state (`status`).

3. **`YOUTUBE_VIDEOS` Schema**
   - Tracks imported external multimodal media logic.
   - Maintains references to the unique 11-character YouTube hash (`video_id`) and the complete HTTP stream (`video_url`).
   - Employs binary flags (`is_transcribed`, `is_indexed`) confirming when OpenAI Whisper and Sentence-Transformers successfully finish generating arrays for Qdrant storage.
   - Connected strictly to the `USERS` schema via a Foreign Key to ensure strict multi-tenant isolation.

4. **`YOUTUBE_QA_HISTORY` Schema**
   - Stores the user's conversational interaction logs for session history.
   - Relies on dual Foreign Keys: `user_id` mapping the chat log strictly to the authenticated user, and `video_id` mapping the interaction to the specific video providing context.
   - Stores the raw text `question` and the LLaMA 3.1 formulated `answer`.
   - Utilizes a `JSONB` data type to store the exact `sources`, capturing Qdrant IDs to mathematically verify answer provenance.
