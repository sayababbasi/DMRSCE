# 00 — Project Overview

## Project Name
**D-MRSCE** 
---

## Purpose (One Line)
DM-RSCE is an AI-powered, fully offline research assistant that lets users chat with PDFs and YouTube videos using local Large Language Models (LLMs), generate summaries, create study aids, and interact via voice — all without sending data to any external cloud service.

---

## Problem Statement

Students, researchers, and professionals face several challenges:
1. **Information overload** — PDFs and lecture videos contain vast knowledge that takes hours to read/watch.
2. **No intelligent search** — Traditional keyword search misses semantic meaning.
3. **Privacy concerns** — Cloud AI tools (ChatGPT, Gemini) send documents to external servers.
4. **Passive learning** — No interactive tools to test understanding of uploaded content.
5. **Accessibility barriers** — Multilingual content (English/Urdu) is hard to process uniformly.

---

## Objectives

| # | Objective |
|---|-----------|
| 1 | Build a Retrieval-Augmented Generation (RAG) pipeline for PDF and YouTube content |
| 2 | Run Llama 3.1 8B locally (GGUF format) for completely private inference |
| 3 | Implement Whisper ASR for YouTube audio transcription |
| 4 | Implement MeloTTS for text-to-speech output |
| 5 | Build hybrid search (dense vector + BM25 sparse) for better retrieval |
| 6 | Add study aids — flashcards (Leitner system), MCQ quizzes, concept maps |
| 7 | Provide a workspace system to group documents and videos together |
| 8 | Expose everything through a clean Next.js frontend |

---

## Features at a Glance

| Feature | Description |
|---------|-------------|
| PDF Q&A | Upload any PDF, ask natural language questions |
| YouTube Q&A | Paste a YouTube URL, get transcription + Q&A |
| Summarization | Short / Medium / Detailed summaries with key points |
| Study Aids | Flashcards (Spaced Repetition), MCQ Quiz, Concept Maps |
| Speech-to-Text | Record audio query, transcribed by Whisper |
| Text-to-Speech | Listen to AI answers via MeloTTS |
| Workspaces | Group multiple PDFs + videos for unified Q&A |
| Authentication | JWT-based user auth (signup, login, logout) |
| Admin Dashboard | System-wide analytics and user management |
| Privacy-First | All AI models run locally; no cloud API calls |

---

## Technologies Used

### Backend
| Technology | Version | Purpose |
|-----------|---------|---------|
| Python | 3.11 | Core language |
| FastAPI | 0.115.5 | REST API framework |
| SQLAlchemy | 2.0.36 | ORM for PostgreSQL |
| PostgreSQL | 15+ | Relational database |
| Qdrant | 1.12.1 | Vector database |
| Llama-cpp-python | 0.2.90 | Local LLM inference (GGUF) |
| OpenAI Whisper | latest | Audio transcription (ASR) |
| Sentence-Transformers | 3.1.1 | Text embeddings |
| MeloTTS | latest | Text-to-speech |
| yt-dlp | 2024.12+ | YouTube audio download |
| PyMuPDF | 1.24.10 | PDF parsing |
| rank-bm25 | latest | BM25 lexical search |
| python-jose | 3.3.0 | JWT token handling |
| passlib + bcrypt | 1.7.4 | Password hashing |

### Frontend
| Technology | Version | Purpose |
|-----------|---------|---------|
| Next.js | 15.0 | React-based web framework |
| TypeScript | 5.3.3 | Type-safe JavaScript |
| Tailwind CSS | 3.3.6 | Utility-first styling |
| Axios | 1.6.2 | HTTP client |
| Framer Motion | 10.16 | Animations |
| Zustand | 4.4.7 | Client state management |

---

## Key Design Decisions

| Decision | Reason |
|----------|--------|
| Local LLM (GGUF) | Privacy — user data never leaves the machine |
| Qdrant vector DB | Fast approximate nearest neighbor search for embeddings |
| PostgreSQL | Reliable relational storage for users, history, sessions |
| Hybrid Search (BM25 + Dense) | BM25 catches exact keyword matches; dense catches semantic meaning — combined gives best recall |
| HyDE | Transforms short user query into a full hypothetical answer for better embedding match |
| Cross-Encoder Reranking | More accurate scoring than bi-encoder after initial retrieval |
| Leitner System | Scientifically proven spaced repetition for memory retention |
| JWT (not sessions) | Stateless authentication — scalable, no server-side session store needed |
| FastAPI | Async support, automatic OpenAPI docs, Pydantic validation |
| Next.js App Router | Server-side rendering, file-based routing, TypeScript by default |
