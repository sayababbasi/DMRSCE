# DM-RSCE: Comprehensive Viva Report (Extended Edition)

## 1. Project Overview
**Project Name**: DM-RSCE (Dynamic Multi-Modal Research Synthesis and Content Enrichment)
**Purpose**: A comprehensive research tool designed to synthesize information from various sources, primarily PDFs and YouTube videos. It provides intelligent summaries, AI-powered chat interactions, educational material generation (quizzes/flashcards), and text-to-speech capabilities.

---

## 2. System Architecture & Tech Stack Details

In your viva, the examiner will want to know *why* you chose specific technologies and *how* they function. Here is a detailed breakdown.

### 2.1 Backend: FastAPI
*   **What is it?** A modern, fast (high-performance) web framework for building APIs with Python.
*   **What work it does in the project:** It acts as the central brain of the application. It receives requests from the Next.js frontend, routes them to the correct Machine Learning modules, handles database operations, and returns the AI-generated responses.
*   **How it works:** It uses Python's `asyncio` to handle many requests concurrently without freezing. For example, while waiting for the LLM to generate text, FastAPI can serve another user's request to fetch their dashboard.

### 2.2 Relational Database: PostgreSQL
*   **What is it?** An open-source, highly stable relational database.
*   **What work it does in the project:** Stores structured data that requires exact relationships. This includes User accounts, Chat History, Video Metadata (title, duration), and PDF metadata.
*   **How it works:** We use `SQLAlchemy` (an ORM - Object Relational Mapper) in Python to write Python code that automatically gets translated into SQL queries to read and write to Postgres safely.

### 2.3 Vector Database: Qdrant
*   **What is it?** A specialized database built to store and search through "Vector Embeddings" (arrays of numbers representing the meaning of text).
*   **What work it does in the project:** It stores all the processed text chunks from PDFs and YouTube transcripts. When a user asks a question, Qdrant searches for the most relevant text chunks to answer that question.
*   **How it works:** Instead of doing a keyword match (like searching for exactly the word "dog"), Qdrant performs "Semantic Search". It calculates the mathematical distance (Cosine Similarity) between the user's question vector and all the stored text vectors. The vectors that are mathematically closest are returned as the most relevant context.

### 2.4 Transcription: OpenAI Whisper
*   **What is it?** A state-of-the-art automatic speech recognition (ASR) system.
*   **What work it does in the project:** It converts the audio extracted from YouTube videos into timestamped text transcripts.
*   **How it works:** Whisper uses a neural network trained on massive amounts of multilingual audio. It listens to chunks of the audio file and predicts the text word-by-word, generating a highly accurate transcript along with the exact start and end times for each sentence.

### 2.5 Large Language Model: LLaMA 3.1 / Mistral
*   **What is it?** An advanced, open-source Large Language Model capable of understanding and generating human-like text.
*   **What work it does in the project:** It is the core intelligence of DM-RSCE. It generates summaries of videos, answers user questions in the chat, and creates flashcards and quizzes.
*   **How it works:** It predicts the next word based on the context provided to it. In our project, we use a technique called RAG (Retrieval-Augmented Generation). We give LLaMA a specific prompt: *"Here is context from a video: [retrieved chunks]. Based ONLY on this, answer the user's question."* This forces the LLM to be accurate and prevents it from hallucinating.

---

## 3. Core Modules & Important Files Deep Dive

This section explains the actual code files you wrote, what they do, and how they function line-by-line.

### 3.1 YouTube Processing Pipeline
*   **What is this module?** The system that turns a raw YouTube URL into searchable, intelligent text.
*   **What work it does:** Downloads video, extracts audio, transcribes audio to text, breaks the text into chunks, and stores it in Qdrant.

#### File: `backend/app/ml/youtube/audio_extractor.py`
*   **What it is:** A utility script interacting with FFmpeg.
*   **What work it does:** It prepares raw audio for the AI models. Whisper requires audio in a very specific format to work efficiently.
*   **How it works:**
    *   `get_audio_info()`: Runs the `ffprobe` command to check the audio's sample rate and quality.
    *   `extract_wav()`: Runs an `ffmpeg` command line process to convert the video into a `16kHz WAV` file, combining stereo into a single mono channel to drastically speed up transcription.

#### File: `backend/app/api/yt_qa.py`
*   **What it is:** The FastAPI router that orchestrates the entire YouTube feature.
*   **What work it does:** Connects the frontend API calls to the background machine learning processes.
*   **How it works:**
    *   **Endpoint `process_youtube_video()`**: First, it checks the PostgreSQL database to see if the video was already processed to save time (Caching). If not, it triggers the download. It then uses `asyncio` and `ThreadPoolExecutor` to run the heavy Whisper transcription in the background *without* blocking the whole server. It cleans the text, breaks it into smaller paragraphs (chunks), generates embeddings for them, and pushes them to Qdrant.
    *   **Memory Management:** The code actively calls `gc.collect()` and `torch.cuda.empty_cache()` after Whisper finishes to free up RAM so the Embedding models have enough space to run.

### 3.2 PDF Intelligence Module
*   **What is this module?** The system that allows users to chat with their documents.
*   **What work it does:** Parses PDFs, extracts text from pages, and enables RAG-based Q&A.

#### File: `backend/app/api/pdf_qa.py`
*   **What it is:** The API router for PDF handling.
*   **What work it does:** Handles file uploads and document queries.
*   **How it works:**
    *   **Endpoint `upload_pdf()`**: Receives the binary PDF file. It first checks if a file with the same name exists, and if so, deletes the old records from both Postgres and Qdrant to allow overwriting. It saves the file to disk, runs the PDF parser to extract text, chunks the text, embeds it, and saves it to Qdrant.
    *   **Endpoint `ask_question()`**: Receives a user's question. It converts the question into an embedding vector, searches Qdrant for the closest matching PDF chunks, and feeds those chunks into the LLM via `get_qa_chain()` to generate the final answer.

### 3.3 Study Material Generator
*   **What is this module?** An educational tool that builds learning aids from processed documents.
*   **What work it does:** Automatically generates flashcards, multiple-choice quizzes, and concept maps.

#### File: `backend/app/ml/study/study_generator.py`
*   **What it is:** A Python class that interfaces directly with the LLaMA model.
*   **What work it does:** Uses clever "Prompt Engineering" to force the LLM to output structured JSON data instead of plain text.
*   **How it works:**
    *   `generate_flashcards()`: Sends a strict system prompt to the LLM: *"Output ONLY a valid JSON array. Each element must have 'front' and 'back' keys."* It then provides the text chunks as context. It includes regex parsers (`_extract_json`) to safely extract the JSON array even if the LLM accidentally adds extra conversational text.
    *   `generate_quiz()` (Adaptive Difficulty): It checks the user's history array. If the ratio of correct answers is > 80%, it alters the LLM prompt to say *"Generate HARDER questions that require deep analysis."* If the ratio is < 50%, it changes the prompt to *"Generate EASIER questions with clear answers."*

---

## 4. How the "RAG" (Retrieval-Augmented Generation) Flow Works

If the examiner asks: **"Explain exactly what happens when I type a question in the chat."**

1.  **User Input:** The user types "What did the video say about Machine Learning?".
2.  **Embedding:** The backend takes this exact string and passes it to `Sentence-Transformers`. It is converted into a vector (an array of e.g., 384 numbers).
3.  **Vector Search:** The system connects to **Qdrant**. It asks Qdrant: *"Find me the top 5 stored chunks for this specific video ID whose vectors are mathematically closest (Cosine Similarity) to my question's vector."*
4.  **Retrieval:** Qdrant instantly returns the 5 most relevant paragraphs of text from the transcript.
5.  **Reranking (Context Optimization):** Because initial search can sometimes be slightly off, a `Reranker` algorithm double-checks the top results and sorts them so the absolute most relevant chunk is placed first.
6.  **Prompt Construction:** The system creates a massive string that looks like this:
    *   *System:* You are an AI assistant. Answer the question using ONLY the provided context.
    *   *Context:* [Chunk 1: "Machine learning is the study of computer algorithms..."] [Chunk 2: ...]
    *   *User Question:* What did the video say about Machine Learning?
7.  **LLM Generation:** This massive string is fed into the **LLaMA 3.1** model. Because the context is injected directly into its prompt, the LLM generates a perfectly accurate answer based *only* on your video, without hallucinating.

---

## 5. Typical Viva Questions & How to Answer Them

**Q: Why use Qdrant instead of just doing a normal `LIKE %keyword%` search in PostgreSQL?**
*A: "PostgreSQL's text search is based on exact keyword matches. If a user searches for 'automobile', Postgres won't find a paragraph that only uses the word 'car'. Qdrant is a Vector Database. Because we embed text into semantic vectors, Qdrant understands the actual meaning. It knows 'automobile' and 'car' represent the same concept in vector space, allowing for much smarter, human-like searching."*

**Q: Your project uses Heavy Machine Learning models. How do you prevent the server from crashing or freezing when a user uploads a 1-hour video?**
*A: "I implemented asynchronous processing and Thread Pools. In `yt_qa.py`, the Whisper transcription is sent to a `ThreadPoolExecutor` running in the background. This allows FastAPI's main event loop to remain free to serve other users. Furthermore, I added strict memory management—manually calling `gc.collect()` and `torch.cuda.empty_cache()` after transcription finishes to immediately free RAM before the Embedding models load."*

**Q: How do you guarantee the AI doesn't give fake information (hallucinate)?**
*A: "I used the RAG (Retrieval-Augmented Generation) architecture. The LLM is strictly instructed via Prompt Engineering to ONLY answer using the context chunks retrieved from Qdrant. If the answer isn't in the context, it is programmed to say it doesn't know, rather than making something up."*

**Q: Explain how your Adaptive Quiz feature actually adapts.**
*A: "In `study_generator.py`, the `generate_quiz` function accepts the user's past answer history. I calculate their success ratio. If they score above 80%, the system dynamically injects an instruction into the LLM's system prompt telling it to increase the difficulty and require synthesis. If they score poorly, the prompt is altered to request easier, more direct questions."*
