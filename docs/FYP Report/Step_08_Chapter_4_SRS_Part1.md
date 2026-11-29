# Chapter 4: SOFTWARE REQUIREMENTS SPECIFICATION (SRS)

## 4.1 Introduction

### 4.1.1 Document Purpose
This Software Requirements Specification (SRS) serves as the definitive technical blueprint for the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE). The purpose of this document is to explicitly define the functional, non-functional, and interface requirements necessary for the successful implementation, testing, and deployment of the D-MRSCE architecture. This document is intended for software architects, backend and frontend developers, quality assurance engineers, and project evaluators involved in the final year project assessment to ensure that the final system aligns precisely with the proposed scope.

### 4.1.2 Product Scope
The D-MRSCE system is a localized, multimodal artificial intelligence web application designed to alleviate cognitive overload during extensive literature and media review. 

**In-Scope Boundaries:** 
*   Ingestion, parsing, and semantic chunking of structured textual files strictly in Portable Document Format (PDF).
*   Automated downloading and high-fidelity transcription of audio-visual media specifically via public YouTube URLs.
*   Generation of high-dimensional vector embeddings and indexing within a localized vector space.
*   Contextually grounded conversational generation (Interactive Q&A) and automated document summarization.
*   Neural Text-to-Speech (TTS) synthesis for the auditory playback of AI-generated summaries.

**Out-of-Scope Boundaries:**
*   Real-time transcription or processing of live audio/video broadcasting streams.
*   Ingestion of alternative textual formats (e.g., .docx, .epub) or the processing of raw, locally uploaded video files (e.g., .mp4, .mkv).
*   Deployment as a public-facing, multi-tenant cloud Software-as-a-Service (SaaS). The current architecture strictly prioritizes localized data privacy and is engineered for local or private-cluster deployment.

### 4.1.3 Definitions, Acronyms, and Abbreviations
*   **LLM (Large Language Model):** A deep learning algorithm capable of recognizing, summarizing, translating, and generating human language based on vast pre-trained parameter weights (e.g., LLaMA 3.1).
*   **RAG (Retrieval-Augmented Generation):** An architectural paradigm that grounds LLM responses by retrieving factual data from an external, verified knowledge base prior to text generation, effectively mitigating generative hallucinations.
*   **Embedding:** A mathematical vector representation of unstructured data (text chunks or audio transcripts) in a high-dimensional continuous space, allowing computational measurement of semantic meaning.
*   **Vector Database:** A specialized database engine (e.g., Qdrant) optimized for storing embeddings and performing high-speed cosine similarity and nearest-neighbor vector searches.
*   **ASR (Automatic Speech Recognition):** Technology that converts spoken language audio streams into readable text transcripts. D-MRSCE utilizes localized OpenAI Whisper for this purpose.
*   **TTS (Text-to-Speech):** Technology that synthesizes human-sounding speech from raw text, implemented in this system via MeloTTS.
*   **API (Application Programming Interface):** A set of protocols for building and integrating application software; the FastAPI backend serves as the core API layer for the frontend UI.
*   **SPA (Single Page Application):** A web application implementation that loads a single HTML document and updates body content dynamically via JavaScript (Next.js).

### 4.1.4 References
This specification adheres strictly to the structural and definitional guidelines outlined in the **IEEE Std 830-1998: IEEE Recommended Practice for Software Requirements Specifications**. Furthermore, the system's operational requirements reference the official documentation for:
*   FastAPI Framework (Python 3.10+)
*   Next.js 15 and React 19 UI Frameworks
*   Qdrant Vector Search Engine
*   HuggingFace Transformers and the `llama.cpp` inferencing engine.

### 4.1.5 Document Overview
The remainder of this chapter is organized sequentially to provide a comprehensive, hierarchical understanding of the system's requirements. Section 4.2 presents an overall description of the product, detailing its perspective within the broader technological ecosystem, its primary functional capabilities, user characteristics, and overarching constraints. Section 4.3 meticulously outlines the specific functional, non-functional, and external interface requirements necessary for strict system compliance. Finally, Section 4.4 provides the Verification Matrix, dictating the analytical testing methodologies required to validate these requirements against the final software build.

## 4.2 Overall Description

### 4.2.1 Product Perspective
D-MRSCE is engineered as a standalone, fully localized, end-to-end web application that operates independently of third-party cloud AI APIs (such as OpenAI's GPT-4 or Anthropic's Claude). It is built upon a highly optimized Client-Server architectural pattern.

From a high-level system boundary perspective, the product functions by interfacing across the following environmental layers:
1.  **Frontend Interaction Layer:** A robust Single Page Application (SPA) built on Next.js and styled with Tailwind CSS. It serves as the sole visual interface for the end-user, managing the Multimodal Workspace Dashboard, file upload states, and client-side routing. State management is handled entirely within the client browser using Zustand.
2.  **Backend Processing Layer:** An asynchronous Python application utilizing the FastAPI framework. It serves as the master orchestrator of the system. This layer processes incoming HTTP REST requests, manages asynchronous background tasks (such as long-running transcriptions), and handles file I/O operations for temporary document storage.
3.  **Data Persistence Layer:** The system employs a hybrid database architecture. Traditional relational data—such as user metadata, secure authentication credentials, and chat session histories—are persisted in PostgreSQL via the SQLAlchemy ORM. Conversely, unstructured high-dimensional semantic data (document chunks and generated embeddings) are persisted in the Qdrant Vector Database.
4.  **External Software/API Integrations:** While the core generative AI and vector search run strictly locally, the system interfaces with the external internet securely to utilize the `yt-dlp` command-line utility for extracting and downloading YouTube media streams directly into the backend processing pipeline.
5.  **Hardware Execution Interfaces:** The backend logic interfaces directly with the host machine's physical hardware, specifically leveraging GPU CUDA toolkits (where available) to execute hardware-accelerated inferencing for the LLaMA 3.1 LLM, the Whisper ASR model, and the underlying Sentence-Transformer embedding models.

<div style="page-break-after: always;"></div>
