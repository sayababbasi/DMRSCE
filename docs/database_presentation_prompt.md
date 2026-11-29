# DMRSCE Database Architecture Presentation Prompt

**Goal:** This document serves as a detailed prompt or script for an 8-slide presentation detailing the database architecture of the DMRSCE project. 

The system uses a relational database (PostgreSQL via SQLAlchemy) for structured data and a vector database (Qdrant) for embeddings. The schema is divided into two primary modules: the **YouTube Module** and the **PDF Module**.

---

## Slide 1: Title & System Overview
**Title:** DMRSCE Database Architecture Overview
**Key Points to Cover:**
*   **System Purpose:** A dual-module intelligent application for analyzing YouTube videos and PDF documents.
*   **Database Stack:** Built using PostgreSQL for robust relational data storage and Qdrant for high-dimensional vector embeddings, orchestrated via SQLAlchemy ORM.
*   **Core Modules:** 
    1.  User Management
    2.  YouTube Processing Module
    3.  PDF Processing Module
*   **Visual Suggestion:** A high-level block diagram showing PostgreSQL and Qdrant connected to the Core App, with users interacting with YouTube and PDF features.

---

## Slide 2: Core User Management
**Title:** User Authentication & Relationships
**Key Points to Cover:**
*   **The `User` Table:** The central entity of the system (`users`).
*   **Fields:** Stores `username`, `email`, `hashed_password`, and role flags (`is_active`, `is_admin`).
*   **Relationships:** A user is the owner of their imported YouTube videos and maintains their own separate interaction histories for Q&A and Summarization.
*   **Design Choice:** Ensures data isolation so each user only sees and queries their own processed content.

---

## Slide 3: YouTube Module - Media & Metadata
**Title:** YouTube Module: Videos and Audio Processing
**Key Points to Cover:**
*   **The `YouTubeVideo` Table:** The core entity for YouTube content. Stores metadata like `video_id`, `title`, `duration`, `view_count`, and processing flags (`is_downloaded`, `is_transcribed`, `is_indexed`).
*   **The `YouTubeAudioFile` Table:** Tracks the physical audio files extracted from videos (`file_type`, `file_path`, `sample_rate`).
*   **Constraint:** Enforces a unique constraint on `(user_id, video_id)` to prevent duplicate video processing for the same user.

---

## Slide 4: YouTube Module - Transcripts & Vectorizing
**Title:** YouTube Module: Transcripts, Chunks, and Embeddings
**Key Points to Cover:**
*   **The `YouTubeTranscript` Table:** Stores the raw, segment-by-segment transcript data extracted from the audio, including `start_time`, `end_time`, and `confidence_score`.
*   **The `YouTubeTranscriptChunk` Table:** To optimize for RAG (Retrieval-Augmented Generation), transcripts are split into manageable chunks using specific chunking strategies.
*   **The `YouTubeEmbedding` Table:** Acts as the bridge between PostgreSQL and Qdrant. It stores the `qdrant_point_id` and `qdrant_collection` references for semantic search.

---

## Slide 5: YouTube Module - User Interactions
**Title:** YouTube Module: Q&A and Summary History
**Key Points to Cover:**
*   **The `YouTubeQAHistory` Table:** Logs every question asked by the user and the AI's response. It stores the `sources` used for the answer as JSONB, tracking LLM usage (`tokens_used`, `model_name`).
*   **The `YouTubeSummaryHistory` Table:** Stores user-requested summaries. It supports different lengths (`short`, `medium`, `detailed`) and stores extracted `key_points` and `sections` as JSONB.
*   **Traceability:** Ensures all AI interactions are logged, allowing users to revisit past queries and summaries.

---

## Slide 6: PDF Module - Document Processing
**Title:** PDF Module: Uploads and Processing
**Key Points to Cover:**
*   **The `PDFDocument` Table:** Handles uploaded PDFs, tracking `filename`, `file_size`, `total_pages`, and processing status (`processing`, `completed`, `failed`).
*   **The `PDFChunk` Table:** Similar to YouTube chunks, PDF text is extracted, chunked, and stored here. It stores the `chunk_id` which corresponds to the UUID in the Qdrant vector database.
*   **Data Structure:** Optimized for text retrieval and semantic search over large documents.

---

## Slide 7: PDF Module - Interactions & System Metrics
**Title:** PDF Module Interactions & System Performance
**Key Points to Cover:**
*   **The `QueryLog` & `SummaryLog` Tables:** Analogous to the YouTube interaction tables, these log Q&A and summarization requests specifically for PDF documents. They store sources, answers, confidence scores, and processing times.
*   **The `SystemMetrics` Table:** A dedicated table to track overall system performance.
*   **Metrics Tracked:** Monitors `total_count`, `avg_processing_time`, `success_count`, and `error_count` for various metric types to ensure system health and API reliability.

---

## Slide 8: Architecture Summary & Scalability
**Title:** Conclusion: A Scalable RAG Architecture
**Key Points to Cover:**
*   **RAG Readiness:** The schema is explicitly designed for Retrieval-Augmented Generation, clearly separating raw text, processed chunks, and vector embeddings.
*   **JSONB Flexibility:** Extensive use of PostgreSQL's `JSONB` for flexible storage of `sources` and `key_points` without needing rigid schema updates.
*   **Future Proofing:** Support for various `embedding_model` and `transcription_model` fields allows the system to upgrade its AI models seamlessly without breaking existing data.
