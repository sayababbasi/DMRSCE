# DOCUMENTATION INDEX

## DM-RSCE — Complete Project Documentation for Viva Preparation

Read in this order for best understanding:

| File | Topic | Priority |
|------|-------|----------|
| 00_Project_Overview.md | Project name, purpose, objectives, tech stack, design decisions | MUST READ |
| 19_Cheat_Sheet.md | One-page reference with all key facts | MUST READ |
| 18_Quick_Revision.md | 30-minute revision summary before viva | MUST READ |
| 01_Architecture.md | System architecture, module structure, data flow | HIGH |
| 02_Folder_Structure.md | Every file explained | HIGH |
| 14_RAG_Deep_Dive.md | RAG pipeline 8 steps with formulas | HIGH |
| 10_Authentication.md | JWT auth, bcrypt, token flow | HIGH |
| 11_Execution_Flow.md | Complete step-by-step flows for all features | HIGH |
| 08_Database.md | All PostgreSQL tables + Qdrant collections | HIGH |
| 09_APIs.md | All API endpoints with request/response | MEDIUM |
| 12_ML_Models.md | Each AI model architecture and config | MEDIUM |
| 13_Study_Module.md | Flashcards, Quiz, Concept Map explained | MEDIUM |
| 15_Frontend.md | Next.js pages, components, state management | MEDIUM |
| 17_Speech_Module.md | Whisper ASR + MeloTTS explained | MEDIUM |
| 04_Function_Reference.md | Every function explained | REFERENCE |
| 16_Viva_Questions.md | 110+ expected Q&A pairs | MUST PRACTICE |

---

## Most Common Viva Topics (Based on Project Complexity)

1. RAG Pipeline - explain each of 8 steps
2. HyDE - what it is, why it helps
3. BM25 + Hybrid Search - why both dense and sparse
4. RRF - formula and how it merges results
5. Cross-Encoder vs Bi-Encoder - difference and when each is used
6. JWT Authentication - complete flow
7. Leitner Spaced Repetition - how it works
8. Llama GGUF - what quantization is, why run locally
9. Whisper - architecture, long audio handling
10. PostgreSQL + Qdrant - why dual database

---

## 30-Second Project Summary (Say This First in Viva)
"DM-RSCE is a privacy-first AI research assistant built as my Final Year Project.
It allows users to upload PDFs and YouTube videos, then ask natural language questions about them.
The system uses an advanced RAG pipeline with hybrid BM25 and vector search, HyDE query expansion, and cross-encoder reranking to retrieve relevant content from a Qdrant vector database.
The retrieved context is then fed to a locally-running Llama 3.1 8B model for answer generation.
Additional features include AI-generated summaries, study flashcards with Leitner spaced repetition, adaptive MCQ quizzes, and voice I/O using Whisper ASR and MeloTTS.
The entire stack uses local models, ensuring complete user privacy."
