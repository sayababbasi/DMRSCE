# Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    User ||--o{ YouTubeVideo : "owns"
    User ||--o{ YouTubeQAHistory : "has"
    User ||--o{ YouTubeSummaryHistory : "has"

    YouTubeVideo ||--o{ YouTubeTranscript : "contains"
    YouTubeVideo ||--o{ YouTubeEmbedding : "has"
    YouTubeVideo ||--o{ YouTubeAudioFile : "has"
    YouTubeVideo ||--o{ YouTubeTranscriptChunk : "has"
    YouTubeVideo ||--o{ YouTubeQAHistory : "has"
    YouTubeVideo ||--o{ YouTubeSummaryHistory : "has"

    YouTubeTranscript ||--o| YouTubeEmbedding : "maps_to"

    PDFDocument ||--o{ PDFChunk : "has"
    PDFDocument ||--o{ QueryLog : "has"
    PDFDocument ||--o{ SummaryLog : "has"

    User {
        int id PK
        string username
        string email
        string hashed_password
        boolean is_active
        boolean is_admin
    }

    YouTubeVideo {
        int id PK
        int user_id FK
        string video_id
        string video_url
        string title
        boolean is_downloaded
        boolean is_transcribed
        boolean is_indexed
    }

    YouTubeTranscript {
        int id PK
        int video_id FK
        int segment_index
        text segment_text
        float start_time
        float end_time
    }

    YouTubeTranscriptChunk {
        int id PK
        int video_id FK
        string chunk_uid
        text text
        float start_time
        float end_time
    }

    YouTubeQAHistory {
        int id PK
        int user_id FK
        int video_id FK
        text question
        text answer
        jsonb sources
    }

    PDFDocument {
        int id PK
        string filename
        string file_path
        int total_pages
        string status
    }

    PDFChunk {
        int id PK
        int document_id FK
        string chunk_id
        text text
    }

    SystemMetrics {
        int id PK
        string metric_type
        int total_count
        float avg_processing_time
    }
```
