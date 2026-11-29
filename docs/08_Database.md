# 08 — Database Documentation

## Overview
DM-RSCE uses two databases:
1. **PostgreSQL** — Relational database for all structured data (users, documents, history, study aids)
2. **Qdrant** — Vector database for semantic similarity search (PDF chunks and YouTube transcript chunks)

---

## PostgreSQL Schema

### Table: `users`
Stores registered user accounts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, indexed | Auto-increment primary key |
| username | String(100) | UNIQUE, NOT NULL, indexed | Login username |
| email | String(255) | UNIQUE, NOT NULL, indexed | User email address |
| hashed_password | String(255) | NOT NULL | bcrypt-hashed password |
| is_active | Boolean | default=True | Account enabled/disabled |
| is_admin | Boolean | default=False | Admin privileges flag |
| created_at | DateTime | server_default=now() | Account creation timestamp |
| updated_at | DateTime | onupdate=now() | Last update timestamp |

**Relationships:**
- One user → Many `youtube_videos` (cascade delete)
- One user → Many `youtube_qa_history` (cascade delete)
- One user → Many `youtube_summary_history` (cascade delete)
- One user → Many `workspaces` (cascade delete)

---

### Table: `workspaces`
Groups of documents and videos for unified Q&A.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK | Auto-increment primary key |
| user_id | Integer | FK → users.id, indexed | Owner |
| name | String(100) | NOT NULL | Workspace name |
| description | Text | nullable | Optional description |
| created_at | DateTime | server_default=now() | Creation timestamp |
| updated_at | DateTime | onupdate=now() | Last update |

**Relationships:**
- Workspace → Many `youtube_videos`
- Workspace → Many `pdf_documents`
- Workspace → Many `chat_sessions`

---

### Table: `chat_sessions`
Groups chat messages into named sessions per workspace.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | String(100) | PK | UUID string |
| user_id | Integer | FK → users.id | Owner |
| workspace_id | Integer | FK → workspaces.id | Parent workspace |
| title | String(255) | NOT NULL | Session display title |
| created_at | DateTime | server_default=now() | Creation timestamp |

---

### Table: `chat_messages`
Individual messages inside a chat session.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK | Auto-increment |
| session_id | String(100) | FK → chat_sessions.id | Parent session |
| role | String(50) | NOT NULL | 'user' or 'assistant' |
| text | Text | NOT NULL | Message text content |
| citations | JSONB | nullable | Source references used |
| created_at | DateTime | server_default=now() | Timestamp |

---

### Table: `youtube_videos`
Metadata and processing state of each YouTube video per user.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Internal ID |
| user_id | Integer FK | Owner user |
| workspace_id | Integer FK | Optional workspace |
| video_id | String(50) | YouTube 11-char video ID |
| video_url | String(500) | Full YouTube URL |
| title | String(500) | Video title |
| description | Text | Video description (truncated to 1000 chars) |
| channel_name | String(500) | Channel name |
| channel_id | String(100) | YouTube channel ID |
| duration_seconds | Integer | Total duration |
| view_count / like_count | Integer | YouTube stats |
| published_at | DateTime | Upload date |
| audio_file_path | String(1000) | Path to downloaded MP3 |
| wav_file_path | String(1000) | Path to converted WAV |
| transcription_file_path | String(1000) | Path to transcript JSON |
| is_downloaded | Boolean | Audio download complete |
| is_transcribed | Boolean | Whisper transcription complete |
| is_indexed | Boolean | Embeddings stored in Qdrant |
| total_segments | Integer | # Whisper output segments |
| total_chunks | Integer | # indexable chunks |
| transcription_model | String(100) | Whisper model size used |
| chunk_strategy | String(50) | Chunking strategy name |

**Unique Constraint:** `(user_id, video_id)` — same video can't be added twice by same user.

---

### Table: `youtube_transcripts`
Stores each Whisper segment for a video.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| video_id | Integer FK | Parent video |
| segment_index | Integer | Position in transcript |
| segment_text | Text | Transcribed text of segment |
| start_time / end_time | Float | Timestamps in seconds |
| confidence_score | Float | Whisper confidence (avg log-prob) |
| no_speech_prob | Float | Probability of silence/no speech |

---

### Table: `youtube_transcript_chunks`
Larger, overlapping chunks created from multiple segments (for RAG).

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| video_id | Integer FK | Parent video |
| chunk_uid | String(64) | Unique hash ID for this chunk |
| chunk_index | Integer | Position in chunk sequence |
| strategy | String(50) | Chunking strategy used |
| text | Text | Full chunk text |
| start_time / end_time / duration | Float | Temporal span |
| num_segments | Integer | How many Whisper segments merged |
| avg_confidence | Float | Average confidence across segments |
| embedding | LargeBinary | Raw embedding bytes (stored locally) |
| embedding_model | String(200) | Model name |

---

### Table: `youtube_embeddings`
Tracks which transcript segments have been indexed in Qdrant.

| Column | Type | Description |
|--------|------|-------------|
| qdrant_point_id | String(100) | UNIQUE - Qdrant vector ID |
| qdrant_collection | String(100) | Collection name |
| embedding_model | String(200) | Model used for embedding |
| embedding_dimension | Integer | Default 384 |

---

### Table: `pdf_documents`
Uploaded and processed PDF files.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| workspace_id | Integer FK | Optional workspace |
| filename | String(255) | UNIQUE — filename as stored |
| file_path | String(500) | Absolute path to file |
| file_size | Integer | File size in bytes |
| total_pages | Integer | PDF page count |
| total_chunks | Integer | Number of text chunks created |
| status | String(50) | 'processing', 'completed', 'failed' |
| title / author | String | PDF metadata |

---

### Table: `pdf_chunks`
Text chunks extracted from PDFs.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| document_id | Integer FK | Parent PDF |
| chunk_id | String(100) | UNIQUE - UUID, matches Qdrant point ID |
| chunk_index | Integer | Position in document |
| text | Text | Chunk text content |
| embedding_dimension | Integer | Dimension of stored embedding |

---

### Table: `query_logs`
Q&A queries and their AI-generated answers (PDF module).

| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Auto-increment |
| document_id | Integer FK | PDF document queried |
| question | Text | User's question |
| answer | Text | LLM-generated answer |
| confidence | Float | Retrieval confidence score |
| total_sources | Integer | Number of source chunks used |
| processing_time | Float | Seconds to generate |
| sources | JSONB | Array of source details |

---

### Table: `summary_logs`
Generated summaries for PDFs.

| Column | Type | Description |
|--------|------|-------------|
| document_id | Integer FK | Parent PDF |
| summary_text | Text | Full summary content |
| summary_length | String(20) | 'small', 'medium', 'large' |
| word_count | Integer | Word count of summary |
| key_points | JSONB | Array of extracted key points |

---

### Table: `evaluation_logs`
RAG quality metrics for each query.

| Column | Type | Description |
|--------|------|-------------|
| query_id | Integer FK | Linked query |
| faithfulness | Float | How well answer sticks to context |
| answer_relevance | Float | Relevance score |
| context_precision | Float | Precision of retrieved chunks |
| context_recall | Float | Recall of retrieved chunks |
| mrr | Float | Mean Reciprocal Rank |
| embedding_ms | Integer | Embedding latency (ms) |
| search_ms | Integer | Search latency (ms) |
| rerank_ms | Integer | Reranking latency (ms) |
| generation_ms | Integer | LLM generation latency (ms) |
| total_ms | Integer | Total end-to-end latency (ms) |

---

### Study Aids Tables

#### `study_flashcards`
| Column | Description |
|--------|-------------|
| user_id FK | Owner |
| source_type | 'pdf' or 'youtube' |
| source_id | document_id or video_id |
| front_text | Question side of card |
| back_text | Answer side of card |
| box_level | Leitner box (1-5) |
| next_review | Next scheduled review datetime |
| times_reviewed / times_correct | Statistics |

#### `quiz_sessions`
| Column | Description |
|--------|-------------|
| id | UUID string PK |
| user_id FK | Owner |
| difficulty | 'easy', 'medium', 'hard', 'adaptive' |
| total_questions | Count of questions |
| correct_answers | Count correct |
| score | Percentage score |
| completed_at | Completion timestamp (null if ongoing) |

#### `quiz_questions`
| Column | Description |
|--------|-------------|
| session_id FK | Parent session |
| question_text | MCQ question |
| options | JSONB array of 4 choices |
| correct_index | 0–3 correct answer index |
| user_answer | User's chosen index |
| is_correct | Boolean result |
| explanation | Why correct answer is right |

#### `concept_nodes`
Mind map nodes extracted from content.

| Column | Description |
|--------|-------------|
| node_id | String like 'n1', 'n2' |
| label | Concept name |
| description | Brief explanation |

#### `concept_edges`
Relationships between concept nodes.

| Column | Description |
|--------|-------------|
| source_node_id / target_node_id | Connected node IDs |
| label | Relationship verb ('uses', 'contains', etc.) |

---

## Qdrant Vector Database

### Collection: `pdf_documents`
- **Vector size:** 384 dimensions
- **Distance metric:** Cosine similarity
- **Payload fields stored per point:**
  - `text` — chunk text content
  - `document_filename` — filename for filtering
  - `document_id` — PostgreSQL document ID
  - `chunk_index` — position in document
  - `chunk_id` — UUID matching PostgreSQL chunk_id

### Collection: `youtube_transcripts`
- **Vector size:** 384 dimensions
- **Payload fields:**
  - `text` — chunk text
  - `youtube_video_id` — YouTube 11-char ID (for filtering)
  - `video_id` — PostgreSQL video ID
  - `start_time / end_time / duration` — temporal info
  - `chunk_index` — position
  - `chunk_uid` — unique chunk ID

### Why Two Separate Collections?
PDFs and YouTube videos have different metadata structures (page numbers vs. timestamps), making separate collections cleaner for filtering.

---

## Entity Relationship Summary

```
users (1) ─────── (N) workspaces
users (1) ─────── (N) youtube_videos
users (1) ─────── (N) study_flashcards
users (1) ─────── (N) quiz_sessions

workspaces (1) ── (N) youtube_videos
workspaces (1) ── (N) pdf_documents
workspaces (1) ── (N) chat_sessions

youtube_videos (1) ── (N) youtube_transcripts
youtube_videos (1) ── (N) youtube_transcript_chunks
youtube_videos (1) ── (N) youtube_qa_history
youtube_videos (1) ── (N) youtube_summary_history

pdf_documents (1) ── (N) pdf_chunks
pdf_documents (1) ── (N) query_logs
pdf_documents (1) ── (N) summary_logs

query_logs (1) ── (1) evaluation_logs
quiz_sessions (1) ── (N) quiz_questions
```

---

## Why PostgreSQL + Qdrant (Dual Database)?

| Requirement | Why PostgreSQL | Why Qdrant |
|-------------|----------------|------------|
| Store user data | Relational, ACID compliant | Not designed for relational |
| Text search | SQL queries | Not for keyword search |
| Semantic search | Cannot do vector math | Designed for it |
| History/logs | Structured, queryable | Overkill |
| Embeddings lookup | Would be slow (no ANN index) | Fast ANN with HNSW |
