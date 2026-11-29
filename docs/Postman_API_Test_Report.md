# DM-RSCE: Postman API Test Report

This report outlines the primary API endpoints for the DM-RSCE backend, including the required request payloads, headers, and expected responses. You can use this guide to quickly set up your Postman workspace for testing or demonstrating the API.

---

## 1. Authentication Endpoints

> [!IMPORTANT]
> All protected endpoints require a valid JWT token in the `Authorization` header. Format: `Bearer <your_token>`

### 1.1 Sign Up
*   **Endpoint**: `POST /api/auth/signup`
*   **Description**: Registers a new user.
*   **Headers**: `Content-Type: application/json`
*   **Body** (JSON):
    ```json
    {
        "username": "testuser",
        "email": "test@example.com",
        "password": "securepassword123"
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "message": "User registered successfully",
        "username": "testuser",
        "email": "test@example.com"
    }
    ```

### 1.2 Login
*   **Endpoint**: `POST /api/auth/login`
*   **Description**: Authenticates a user and returns a JWT access token.
*   **Headers**: `Content-Type: application/json`
*   **Body** (JSON):
    ```json
    {
        "username": "testuser",
        "password": "securepassword123"
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR...",
        "token_type": "bearer"
    }
    ```

---

## 2. YouTube Intelligence Endpoints

### 2.1 Process YouTube Video
*   **Endpoint**: `POST /api/youtube/process`
*   **Description**: Downloads a video, transcribes audio using Whisper, chunks the text, and stores embeddings in Qdrant.
*   **Headers**: 
    *   `Content-Type: application/json`
    *   `Authorization: Bearer <token>`
*   **Body** (JSON):
    ```json
    {
        "url": "https://www.youtube.com/watch?v=EXAMPLE",
        "force": false
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "video_id": 1,
        "youtube_video_id": "EXAMPLE",
        "title": "Example Video Title",
        "status": "success",
        "message": "This video is already processed and ready to use!",
        "total_chunks": 45
    }
    ```

### 2.2 Ask Question (YouTube)
*   **Endpoint**: `POST /api/youtube/ask`
*   **Description**: Queries the LLaMA model based on the processed YouTube transcript.
*   **Headers**: 
    *   `Content-Type: application/json`
    *   `Authorization: Bearer <token>`
*   **Body** (JSON):
    ```json
    {
        "query": "What is the main topic of this video?",
        "youtube_video_id": "EXAMPLE",
        "top_k": 5
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "answer": "The main topic of the video is Machine Learning fundamentals...",
        "sources": [...],
        "confidence": 0.95,
        "total_sources": 5
    }
    ```

---

## 3. PDF Intelligence Endpoints

### 3.1 Upload & Process PDF
*   **Endpoint**: `POST /api/pdf/upload`
*   **Description**: Uploads a PDF file, extracts text, chunks it, and indexes it into the vector database.
*   **Headers**: 
    *   `Authorization: Bearer <token>`
*   **Body** (form-data):
    *   Key: `file` (Type: File) -> Select a PDF file.
*   **Expected Response** (200 OK):
    ```json
    {
        "filename": "research_paper.pdf",
        "status": "completed",
        "total_chunks": 120,
        "total_pages": 15,
        "message": "PDF uploaded and processed successfully",
        "document_id": 1
    }
    ```

### 3.2 Ask Question (PDF)
*   **Endpoint**: `POST /api/pdf/ask`
*   **Description**: Asks a question against the uploaded PDF document.
*   **Headers**: 
    *   `Content-Type: application/json`
    *   `Authorization: Bearer <token>`
*   **Body** (JSON):
    ```json
    {
        "question": "What is the conclusion of the paper?",
        "filename": "research_paper.pdf",
        "top_k": 3
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "answer": "The conclusion states that the proposed algorithm is 20% faster...",
        "sources": [...],
        "confidence": 0.88,
        "total_sources": 3
    }
    ```

---

## 4. Study Generator Endpoints

### 4.1 Generate Flashcards
*   **Endpoint**: `POST /api/study/flashcards/generate`
*   **Description**: Uses the LLM to automatically generate educational flashcards from a processed document.
*   **Headers**: 
    *   `Content-Type: application/json`
    *   `Authorization: Bearer <token>`
*   **Body** (JSON):
    ```json
    {
        "source_type": "pdf",
        "source_id": 1,
        "count": 5
    }
    ```
*   **Expected Response** (200 OK):
    ```json
    {
        "count": 5,
        "flashcards": [
            {
                "id": 1,
                "front": "What does RAG stand for?",
                "back": "Retrieval-Augmented Generation",
                "box_level": 1
            }
        ]
    }
    ```

### 4.2 Start Adaptive Quiz
*   **Endpoint**: `POST /api/study/quiz/start`
*   **Description**: Generates multiple-choice questions dynamically based on text difficulty.
*   **Headers**: 
    *   `Content-Type: application/json`
    *   `Authorization: Bearer <token>`
*   **Body** (JSON):
    ```json
    {
        "source_type": "youtube",
        "source_id": 1,
        "difficulty": "medium",
        "question_count": 3
    }
    ```

---

## 5. System Endpoints

### 5.1 Health Check
*   **Endpoint**: `GET /health`
*   **Description**: Verifies that the FastAPI server is running.
*   **Headers**: None required.
*   **Expected Response** (200 OK):
    ```json
    {
        "status": "ok"
    }
    ```

> [!TIP]
> When testing in Postman, consider setting up an **Environment Variable** for `{{token}}`. After hitting the `/api/auth/login` endpoint, you can automatically capture the token using a Postman script and apply it to all other requests.
