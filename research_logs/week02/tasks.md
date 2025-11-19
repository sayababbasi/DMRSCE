# Week 02 – Developer 2 (YouTube + Speech)
Week #: 2  
Contributor: **Bilal Waleed**

## Day 6 – 2025-11-18

### 1. Tasks Completed:
   - **Word Repetition Fix:** Fixed word repetition issue in transcription by disabling `condition_on_previous_text` for Urdu/Hindi languages
   - **YouTubeEmbedding Table Fix:** Implemented proper embedding save functionality to `YouTubeEmbedding` table with `qdrant_point_id` generation
   - **Urdu/Hindi Language Detection:** Improved language detection with Unicode range checking and language code normalization
   - **Roman Urdu Support:** Added Roman Urdu detection and filler word removal support
   - **Test Suite Enhancement:** Updated `complete_pipeline_test.py` with comprehensive tests for all fixes

### 2. Technical Learnings:
   - **Word Repetition Issue:** `condition_on_previous_text` parameter Urdu/Hindi transcription mein words repeat kar raha tha. Solution: Disable for non-English languages
   - **Embedding Table Structure:** `YouTubeEmbedding` table requires `transcript_id` aur `qdrant_point_id` for proper relationship mapping
   - **Language Detection:** Unicode ranges use karke Urdu (\u0600-\u06FF) aur Hindi (\u0900-\u097F) scripts detect kar sakte hain
   - **Roman Urdu:** Common Roman Urdu words detect karke text cleaning improve kar sakte hain

### 3. Testing Logs / Screen Evidence:
   - See `testing-results.md` for detailed test results
   - All Day 6 tests PASSED
   - Complete pipeline test successful with all quality checks

### 4. Problems Identified & Fixes:
   - **Word Repetition:** Fixed by disabling `condition_on_previous_text` for Urdu/Hindi
   - **YouTubeEmbedding Table Empty:** Fixed by adding proper save logic in `yt_qa.py` and test file
   - **Similarity Score Null:** Explained that `similarity_score` is calculated during query/search operations, not initial save
   - **Parameter Name Conflict:** Fixed `detect_roman_urdu` parameter name conflict in `text_cleaner.py`

### 5. Next Week Objectives:
   - Implement Qdrant vector database integration for embeddings
   - Build LLM context engine for YouTube QA using chunks
   - Add semantic search functionality
   - Implement query endpoint with similarity scoring
   - Add summarization functionality

## Day 7 – 2025-11-19
Contributor: **Bilal Waleed**

### 1. Tasks Completed:
   - **Qdrant Vector Database Setup:** Implemented Qdrant client with connection pooling, HNSW indexing, and in-memory fallback
   - **Qdrant Test Suite:** Created comprehensive test script (`test_qdrant_setup.py`) with 4 test cases (all passed)
   - **Complete Pipeline Integration:** Added Qdrant indexing step to complete pipeline test.
   - **Foreign Key Fix:** Fixed database constraint issue by deleting embeddings before transcripts in `whisper_infer.py`

### 2. Technical Learnings:
   - **Qdrant Setup:** Qdrant client supports both server mode and in-memory mode for testing
   - **HNSW Indexing:** Enabled HNSW indexing (m=16, ef_construct=100) for fast similarity search
   - **Connection Pooling:** Implemented retry logic and health checks for robust connections
   - **Metadata Schema:** Proper payload structure with video_id, chunk_id, timestamps, and text for search

### 3. Testing Logs:
   - See `testing-results.md` for detailed test results
   - All Day 7 Qdrant tests PASSED (4/4)
   - Complete pipeline test successful with Qdrant indexing

### 4. Problems Identified & Fixes:
   - **Foreign Key Constraint:** Fixed by deleting `YouTubeEmbedding` records before `YouTubeTranscript` deletion
   - **Qdrant Server Unavailable:** Implemented automatic fallback to in-memory mode for testing
   - **Connection Pooling Test (5/6 → 6/6):** Fixed by implementing shared instance reuse for in-memory mode to maintain collection state across tests
   - **Cleanup Error:** Fixed point deletion error handling by checking point existence before deletion


# Week2– Developer 1 (PDF+ RAG)

## Day 1– 17-11-2025(Focused on testing PDF processing pipeline)
Contributor: **Aqsa Malik**

   - During Week 1, I focused on setting up and validating the core PDF processing and vector storage pipeline modules. I started by initializing the PDFProcessor and processing some sample PDFs to ensure the system could correctly extract content. Following this, I spent time verifying metadata, sections, and chunk outputs to confirm that the text was being segmented and organized accurately.

   - I also working on test the Qdrant vector storage functions, adding the processed chunks to a Qdrant collection, and ensuring that retrieval using embeddings with optional filename.

   - Looking ahead, I have planned tasks for multi-file processing, advanced retrieval testing, and integration with the RAG engine.

   - Purpose: The main goal of these activities was to validate that the Week 1 pipeline modules are fully functional, reliable, and ready for further development in the upcoming phases.But there are few errors in files which will be correct after further testing of each file.
   